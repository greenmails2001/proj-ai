"""
AI Access Control Models for Open WebUI.

This module implements a comprehensive RBAC (Role-Based Access Control) system
for AI tools and use cases, inspired by OpenProject's permission model and
Oracle ERP's time-based validity patterns.

Database Schema:
- Tool & UseCase registries with hierarchical categories
- Role & Permission definitions (RBAC)
- User/Group role assignments with time-based validity
- Fine-grained access control for individual resources
- Effective permission caching for performance
- Comprehensive audit logging

Author: Open WebUI Team
Created: 2026-01-27
"""

import logging
import time
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, List, Dict, Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Integer,
    String,
    Text,
    ForeignKey,
    CheckConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import ARRAY

from open_webui.internal.db import Base, JSONField, get_db
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])


####################
# Enums
####################


class ResourceStatus(str, Enum):
    """Status of tool/usecase resources."""
    DRAFT = "draft"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    DISABLED = "disabled"


class ToolSource(str, Enum):
    """Source/origin of AI tools."""
    MCP = "mcp"
    LANGCHAIN = "langchain"
    CUSTOM = "custom"
    N8N = "n8n"
    OPENPROJECT = "openproject"
    VANNA = "vanna"
    RAGFLOW = "ragflow"


class AccessLevel(str, Enum):
    """Fine-grained access levels for resources."""
    VIEW = "view"
    EXECUTE = "execute"
    MANAGE = "manage"


class GrantType(str, Enum):
    """Permission grant types."""
    ALLOW = "allow"
    DENY = "deny"


class RoleType(str, Enum):
    """Role classification types."""
    SYSTEM = "system"
    GLOBAL = "global"
    CUSTOM = "custom"


class TargetType(str, Enum):
    """Target type for access control assignments."""
    GROUP = "group"
    USER = "user"


####################
# SQLAlchemy Models
####################


class AIAccessToolCategory(Base):
    """Tool Category for hierarchical organization."""
    __tablename__ = "aiaccess_tool_category"

    id = Column(String(100), primary_key=True)
    code = Column(String(20), nullable=False)
    name = Column(String(200), nullable=False)
    name_vi = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    description_vi = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)
    parent_id = Column(String(100), ForeignKey("aiaccess_tool_category.id"), nullable=True)
    level = Column(Integer, nullable=False, default=1)
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)


class AIAccessTool(Base):
    """AI Tool Registry - Master table for all AI tools."""
    __tablename__ = "aiaccess_tool"

    id = Column(String(100), primary_key=True)
    code = Column(String(100), nullable=False)
    name = Column(String(200), nullable=False)
    name_vi = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    description_vi = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)
    category_id = Column(String(100), nullable=True)
    source = Column(String(50), nullable=False, default="mcp")
    source_detail = Column(String(200), nullable=True)
    tool_function = Column(String(200), nullable=True)
    module_path = Column(String(300), nullable=True)
    status = Column(String(20), nullable=True, default="active")
    is_public = Column(Boolean, nullable=True, default=False)
    keywords = Column(ARRAY(Text), nullable=True)
    tags = Column(ARRAY(Text), nullable=True)
    execution_count = Column(BigInteger, nullable=True, default=0)
    last_executed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)
    updated_by = Column(String(255), nullable=True)


class AIAccessUseCaseCategory(Base):
    """UseCase Category for hierarchical organization."""
    __tablename__ = "aiaccess_usecase_category"

    id = Column(String(100), primary_key=True)
    code = Column(String(20), nullable=False)
    name = Column(String(200), nullable=False)
    name_vi = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)
    parent_id = Column(String(100), ForeignKey("aiaccess_usecase_category.id"), nullable=True)
    level = Column(Integer, nullable=False, default=1)
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)


class AIAccessUseCase(Base):
    """Use Case Templates - Predefined query patterns."""
    __tablename__ = "aiaccess_usecase"

    id = Column(String(100), primary_key=True)
    code = Column(String(20), nullable=False)
    name = Column(String(200), nullable=False)
    name_vi = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    category_id = Column(String(100), ForeignKey("aiaccess_usecase_category.id"), nullable=True)
    query_template = Column(Text, nullable=True)
    domain = Column(String(50), nullable=True)
    status = Column(String(20), nullable=False, default="active")
    is_public = Column(Boolean, nullable=False, default=False)
    is_popular = Column(Boolean, nullable=False, default=False)
    required_tools = Column(JSONField, nullable=True)
    usage_count = Column(BigInteger, default=0)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)


class AIAccessPermission(Base):
    """Permission definitions."""
    __tablename__ = "aiaccess_permission"

    id = Column(String(100), primary_key=True)
    name = Column(String(200), nullable=False)
    name_vi = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    description_vi = Column(Text, nullable=True)
    resource_type = Column(String(50), nullable=False)
    action = Column(String(50), nullable=False)
    category = Column(String(100), nullable=True)
    sort_order = Column(Integer, nullable=True, default=0)
    is_system = Column(Boolean, nullable=True, default=False)
    created_at = Column(DateTime(timezone=True), nullable=True)


class AIAccessRole(Base):
    """Role definitions for RBAC."""
    __tablename__ = "aiaccess_role"

    id = Column(String(100), primary_key=True)
    name = Column(String(200), nullable=False)
    name_vi = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    description_vi = Column(Text, nullable=True)
    role_type = Column(String(20), nullable=False, default="custom")
    parent_role_id = Column(String(100), nullable=True)
    priority = Column(Integer, nullable=True, default=50)
    is_default = Column(Boolean, nullable=True, default=False)
    is_active = Column(Boolean, nullable=True, default=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)


class AIAccessRolePermission(Base):
    """Role-Permission assignments."""
    __tablename__ = "aiaccess_role_permission"

    role_id = Column(String(100), ForeignKey("aiaccess_role.id"), primary_key=True)
    permission_id = Column(String(100), ForeignKey("aiaccess_permission.id"), primary_key=True)
    grant_type = Column(String(10), nullable=False, default="allow")
    created_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)


class AIAccessGroupRole(Base):
    """Group-Role assignments with time validity."""
    __tablename__ = "aiaccess_group_role"

    group_id = Column(String(255), primary_key=True)
    role_id = Column(String(100), ForeignKey("aiaccess_role.id"), primary_key=True)
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)


class AIAccessUserRole(Base):
    """User-Role assignments (direct, overrides group roles)."""
    __tablename__ = "aiaccess_user_role"

    user_id = Column(String(255), primary_key=True)
    role_id = Column(String(100), ForeignKey("aiaccess_role.id"), primary_key=True)
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    is_override = Column(Boolean, nullable=False, default=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)


class AIAccessToolAccess(Base):
    """Fine-grained tool access control."""
    __tablename__ = "aiaccess_tool_access"

    id = Column(String(100), primary_key=True, default=lambda: str(uuid4()))
    tool_id = Column(String(100), ForeignKey("aiaccess_tool.id"), nullable=False)
    target_type = Column(String(10), nullable=False)
    target_id = Column(String(255), nullable=False)
    access_level = Column(String(20), nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)


class AIAccessUseCaseAccess(Base):
    """Fine-grained use case access control."""
    __tablename__ = "aiaccess_usecase_access"

    id = Column(String(100), primary_key=True, default=lambda: str(uuid4()))
    usecase_id = Column(String(100), ForeignKey("aiaccess_usecase.id"), nullable=False)
    target_type = Column(String(10), nullable=False)
    target_id = Column(String(255), nullable=False)
    access_level = Column(String(20), nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)


class AIAccessEffectivePermission(Base):
    """Cached effective permissions for users."""
    __tablename__ = "aiaccess_effective_permission"

    user_id = Column(String(255), primary_key=True)
    resource_type = Column(String(50), primary_key=True)
    resource_id = Column(String(100), primary_key=True)
    action = Column(String(50), primary_key=True)
    is_granted = Column(Boolean, nullable=False)
    source_role_id = Column(String(100), nullable=True)
    computed_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)


class AIAccessAuditLog(Base):
    """Audit log for all permission changes."""
    __tablename__ = "aiaccess_audit_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    event_type = Column(String(50), nullable=False)
    event_category = Column(String(50), nullable=False)
    action = Column(String(50), nullable=False)
    actor_id = Column(String(255), nullable=True)
    actor_name = Column(String(200), nullable=True)
    actor_ip = Column(String(50), nullable=True)
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(String(100), nullable=True)
    resource_name = Column(String(200), nullable=True)
    old_value = Column(JSONField, nullable=True)
    new_value = Column(JSONField, nullable=True)
    change_summary = Column(Text, nullable=True)
    session_id = Column(String(100), nullable=True)
    request_id = Column(String(100), nullable=True)
    was_successful = Column(Boolean, nullable=False, default=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)


####################
# Pydantic Models
####################


class ToolCategoryModel(BaseModel):
    """Pydantic model for Tool Category."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    description_vi: Optional[str] = None
    icon: Optional[str] = None
    parent_id: Optional[str] = None
    level: int = 1
    sort_order: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ToolModel(BaseModel):
    """Pydantic model for Tool."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    description_vi: Optional[str] = None
    icon: Optional[str] = None
    category_id: Optional[str] = None
    source: str = "mcp"
    source_detail: Optional[str] = None
    tool_function: Optional[str] = None
    module_path: Optional[str] = None
    status: Optional[str] = "active"
    is_public: Optional[bool] = False
    keywords: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    execution_count: Optional[int] = 0
    last_executed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ToolForm(BaseModel):
    """Form for creating/updating tools."""
    code: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    description_vi: Optional[str] = None
    icon: Optional[str] = None
    category_id: Optional[str] = None
    source: str = "mcp"
    source_detail: Optional[str] = None
    tool_function: Optional[str] = None
    module_path: Optional[str] = None
    status: str = "active"
    is_public: bool = False
    keywords: Optional[List[str]] = None
    tags: Optional[List[str]] = None


class UseCaseModel(BaseModel):
    """Pydantic model for UseCase."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None
    query_template: Optional[str] = None
    domain: Optional[str] = None
    status: str = "active"
    is_public: bool = False
    is_popular: bool = False
    required_tools: Optional[List[str]] = None
    usage_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UseCaseForm(BaseModel):
    """Form for creating/updating use cases."""
    code: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None
    query_template: Optional[str] = None
    domain: Optional[str] = None
    status: str = "active"
    is_public: bool = False
    is_popular: bool = False
    required_tools: Optional[List[str]] = None


class RoleModel(BaseModel):
    """Pydantic model for Role."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    description_vi: Optional[str] = None
    role_type: str = "custom"
    parent_role_id: Optional[str] = None
    priority: Optional[int] = 50
    is_default: Optional[bool] = False
    is_active: Optional[bool] = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[str] = None


class RoleForm(BaseModel):
    """Form for creating/updating roles."""
    id: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    role_type: str = "custom"
    priority: int = 50
    is_default: bool = False
    is_active: bool = True


class PermissionModel(BaseModel):
    """Pydantic model for Permission."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    description_vi: Optional[str] = None
    resource_type: str
    action: str
    category: Optional[str] = None
    sort_order: Optional[int] = 0
    is_system: Optional[bool] = False
    created_at: Optional[datetime] = None


class GroupRoleModel(BaseModel):
    """Pydantic model for Group-Role assignment."""
    model_config = ConfigDict(from_attributes=True)

    group_id: str
    role_id: str
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    reason: Optional[str] = None
    created_at: Optional[datetime] = None
    created_by: Optional[str] = None


class UserRoleModel(BaseModel):
    """Pydantic model for User-Role assignment."""
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    role_id: str
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_override: bool = False
    reason: Optional[str] = None
    created_at: Optional[datetime] = None
    created_by: Optional[str] = None


class AssignRoleForm(BaseModel):
    """Form for assigning roles."""
    role_id: str
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    reason: Optional[str] = None


class AuditLogModel(BaseModel):
    """Pydantic model for Audit Log."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    event_category: str
    action: str
    actor_id: Optional[str] = None
    actor_name: Optional[str] = None
    actor_ip: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    resource_name: Optional[str] = None
    old_value: Optional[Dict[str, Any]] = None
    new_value: Optional[Dict[str, Any]] = None
    change_summary: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    was_successful: bool = True
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None


####################
# Repository Classes
####################


class ToolsTable:
    """Repository for AI Tools."""

    def insert_new_tool(
        self, user_id: str, form_data: ToolForm, tool_id: Optional[str] = None
    ) -> Optional[ToolModel]:
        """Insert a new tool."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)
                tool = AIAccessTool(
                    id=tool_id or str(uuid4()),
                    code=form_data.code,
                    name=form_data.name,
                    name_vi=form_data.name_vi,
                    description=form_data.description,
                    description_vi=form_data.description_vi,
                    icon=form_data.icon,
                    category_id=form_data.category_id,
                    source=form_data.source,
                    source_detail=form_data.source_detail,
                    tool_function=form_data.tool_function,
                    module_path=form_data.module_path,
                    status=form_data.status,
                    is_public=form_data.is_public,
                    keywords=form_data.keywords,
                    tags=form_data.tags,
                    execution_count=0,
                    created_at=now,
                    updated_at=now,
                    created_by=user_id,
                    updated_by=user_id,
                )
                db.add(tool)
                db.commit()
                db.refresh(tool)
                return ToolModel.model_validate(tool)
            except Exception as e:
                log.exception(f"Error inserting tool: {e}")
                db.rollback()
                return None

    def get_tool_by_id(self, tool_id: str) -> Optional[ToolModel]:
        """Get tool by ID."""
        with get_db() as db:
            try:
                tool = db.query(AIAccessTool).filter(AIAccessTool.id == tool_id).first()
                return ToolModel.model_validate(tool) if tool else None
            except Exception as e:
                log.exception(f"Error getting tool {tool_id}: {e}")
                return None

    def get_all_tools(
        self, status: Optional[str] = None, limit: int = 100, offset: int = 0
    ) -> List[ToolModel]:
        """Get all tools with optional status filter."""
        with get_db() as db:
            try:
                query = db.query(AIAccessTool)
                if status:
                    query = query.filter(AIAccessTool.status == status)
                tools = query.order_by(AIAccessTool.code).limit(limit).offset(offset).all()
                return [ToolModel.model_validate(t) for t in tools]
            except Exception as e:
                log.exception(f"Error getting tools: {e}")
                return []

    def update_tool_by_id(
        self, tool_id: str, form_data: ToolForm, user_id: str
    ) -> Optional[ToolModel]:
        """Update tool by ID."""
        with get_db() as db:
            try:
                tool = db.query(AIAccessTool).filter(AIAccessTool.id == tool_id).first()
                if not tool:
                    return None
                for key, value in form_data.model_dump(exclude_unset=True).items():
                    setattr(tool, key, value)
                tool.updated_at = datetime.now(timezone.utc)
                tool.updated_by = user_id
                db.commit()
                db.refresh(tool)
                return ToolModel.model_validate(tool)
            except Exception as e:
                log.exception(f"Error updating tool {tool_id}: {e}")
                db.rollback()
                return None

    def delete_tool_by_id(self, tool_id: str) -> bool:
        """Delete tool by ID."""
        with get_db() as db:
            try:
                result = db.query(AIAccessTool).filter(AIAccessTool.id == tool_id).delete()
                db.commit()
                return result > 0
            except Exception as e:
                log.exception(f"Error deleting tool {tool_id}: {e}")
                db.rollback()
                return False

    def increment_execution_count(self, tool_id: str) -> bool:
        """Increment execution count for a tool."""
        with get_db() as db:
            try:
                tool = db.query(AIAccessTool).filter(AIAccessTool.id == tool_id).first()
                if tool:
                    tool.execution_count = (tool.execution_count or 0) + 1
                    tool.last_executed_at = datetime.now(timezone.utc)
                    db.commit()
                    return True
                return False
            except Exception as e:
                log.exception(f"Error incrementing execution count for {tool_id}: {e}")
                return False


class UseCasesTable:
    """Repository for Use Cases."""

    def insert_new_usecase(
        self, user_id: str, form_data: UseCaseForm, usecase_id: Optional[str] = None
    ) -> Optional[UseCaseModel]:
        """Insert a new use case."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)
                usecase = AIAccessUseCase(
                    id=usecase_id or str(uuid4()),
                    code=form_data.code,
                    name=form_data.name,
                    name_vi=form_data.name_vi,
                    description=form_data.description,
                    category_id=form_data.category_id,
                    query_template=form_data.query_template,
                    domain=form_data.domain,
                    status=form_data.status,
                    is_public=form_data.is_public,
                    is_popular=form_data.is_popular,
                    required_tools=form_data.required_tools,
                    usage_count=0,
                    created_at=now,
                    updated_at=now,
                )
                db.add(usecase)
                db.commit()
                db.refresh(usecase)
                return UseCaseModel.model_validate(usecase)
            except Exception as e:
                log.exception(f"Error inserting usecase: {e}")
                db.rollback()
                return None

    def get_all_usecases(
        self, status: Optional[str] = None, limit: int = 100, offset: int = 0
    ) -> List[UseCaseModel]:
        """Get all use cases."""
        with get_db() as db:
            try:
                query = db.query(AIAccessUseCase)
                if status:
                    query = query.filter(AIAccessUseCase.status == status)
                usecases = query.order_by(AIAccessUseCase.code).limit(limit).offset(offset).all()
                return [UseCaseModel.model_validate(u) for u in usecases]
            except Exception as e:
                log.exception(f"Error getting usecases: {e}")
                return []

    def get_usecase_by_id(self, usecase_id: str) -> Optional[UseCaseModel]:
        """Get use case by ID."""
        with get_db() as db:
            try:
                usecase = db.query(AIAccessUseCase).filter(AIAccessUseCase.id == usecase_id).first()
                return UseCaseModel.model_validate(usecase) if usecase else None
            except Exception as e:
                log.exception(f"Error getting usecase {usecase_id}: {e}")
                return None

    def update_usecase_by_id(
        self, usecase_id: str, form_data: UseCaseForm
    ) -> Optional[UseCaseModel]:
        """Update use case by ID."""
        with get_db() as db:
            try:
                usecase = db.query(AIAccessUseCase).filter(AIAccessUseCase.id == usecase_id).first()
                if not usecase:
                    return None
                for key, value in form_data.model_dump(exclude_unset=True).items():
                    setattr(usecase, key, value)
                usecase.updated_at = datetime.now(timezone.utc)
                db.commit()
                db.refresh(usecase)
                return UseCaseModel.model_validate(usecase)
            except Exception as e:
                log.exception(f"Error updating usecase {usecase_id}: {e}")
                db.rollback()
                return None

    def delete_usecase_by_id(self, usecase_id: str) -> bool:
        """Delete use case by ID."""
        with get_db() as db:
            try:
                result = db.query(AIAccessUseCase).filter(AIAccessUseCase.id == usecase_id).delete()
                db.commit()
                return result > 0
            except Exception as e:
                log.exception(f"Error deleting usecase {usecase_id}: {e}")
                db.rollback()
                return False


class RolesTable:
    """Repository for Roles."""

    def get_all_roles(self, active_only: bool = True) -> List[RoleModel]:
        """Get all roles."""
        with get_db() as db:
            try:
                query = db.query(AIAccessRole)
                if active_only:
                    query = query.filter(AIAccessRole.is_active == True)
                roles = query.order_by(AIAccessRole.priority.desc()).all()
                return [RoleModel.model_validate(r) for r in roles]
            except Exception as e:
                log.exception(f"Error getting roles: {e}")
                return []

    def get_role_by_id(self, role_id: str) -> Optional[RoleModel]:
        """Get role by ID."""
        with get_db() as db:
            try:
                role = db.query(AIAccessRole).filter(AIAccessRole.id == role_id).first()
                return RoleModel.model_validate(role) if role else None
            except Exception as e:
                log.exception(f"Error getting role {role_id}: {e}")
                return None

    def insert_new_role(self, form_data: RoleForm, user_id: str) -> Optional[RoleModel]:
        """Insert a new role."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)
                role = AIAccessRole(
                    id=form_data.id,
                    name=form_data.name,
                    name_vi=form_data.name_vi,
                    description=form_data.description,
                    role_type=form_data.role_type,
                    priority=form_data.priority,
                    is_default=form_data.is_default,
                    is_active=form_data.is_active,
                    created_at=now,
                    updated_at=now,
                )
                db.add(role)
                db.commit()
                db.refresh(role)
                return RoleModel.model_validate(role)
            except Exception as e:
                log.exception(f"Error inserting role: {e}")
                db.rollback()
                return None

    def update_role_by_id(self, role_id: str, form_data: RoleForm, user_id: str) -> Optional[RoleModel]:
        """Update role by ID."""
        with get_db() as db:
            try:
                role = db.query(AIAccessRole).filter(AIAccessRole.id == role_id).first()
                if not role:
                    return None
                for key, value in form_data.model_dump(exclude_unset=True, exclude={"id"}).items():
                    setattr(role, key, value)
                role.updated_at = datetime.now(timezone.utc)
                db.commit()
                db.refresh(role)
                return RoleModel.model_validate(role)
            except Exception as e:
                log.exception(f"Error updating role {role_id}: {e}")
                db.rollback()
                return None

    def delete_role_by_id(self, role_id: str) -> bool:
        """Delete role by ID."""
        with get_db() as db:
            try:
                role = db.query(AIAccessRole).filter(AIAccessRole.id == role_id).first()
                if role and role.role_type == "system":
                    log.warning(f"Cannot delete system role: {role_id}")
                    return False
                result = db.query(AIAccessRole).filter(AIAccessRole.id == role_id).delete()
                db.commit()
                return result > 0
            except Exception as e:
                log.exception(f"Error deleting role {role_id}: {e}")
                db.rollback()
                return False


class PermissionsTable:
    """Repository for Permissions."""

    def get_all_permissions(self) -> List[PermissionModel]:
        """Get all permissions."""
        with get_db() as db:
            try:
                perms = db.query(AIAccessPermission).order_by(AIAccessPermission.category).all()
                return [PermissionModel.model_validate(p) for p in perms]
            except Exception as e:
                log.exception(f"Error getting permissions: {e}")
                return []

    def get_permissions_by_role(self, role_id: str) -> List[PermissionModel]:
        """Get permissions for a role."""
        with get_db() as db:
            try:
                perms = (
                    db.query(AIAccessPermission)
                    .join(AIAccessRolePermission, AIAccessPermission.id == AIAccessRolePermission.permission_id)
                    .filter(AIAccessRolePermission.role_id == role_id)
                    .filter(AIAccessRolePermission.grant_type == "allow")
                    .all()
                )
                return [PermissionModel.model_validate(p) for p in perms]
            except Exception as e:
                log.exception(f"Error getting permissions for role {role_id}: {e}")
                return []


class UserRolesTable:
    """Repository for User-Role assignments."""

    def assign_role_to_user(
        self, user_id: str, form_data: AssignRoleForm, assigner_id: str
    ) -> Optional[UserRoleModel]:
        """Assign a role to a user."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)
                user_role = AIAccessUserRole(
                    user_id=user_id,
                    role_id=form_data.role_id,
                    valid_from=form_data.valid_from or now,
                    valid_until=form_data.valid_until,
                    reason=form_data.reason,
                    created_at=now,
                    created_by=assigner_id,
                )
                db.add(user_role)
                db.commit()
                db.refresh(user_role)
                return UserRoleModel.model_validate(user_role)
            except Exception as e:
                log.exception(f"Error assigning role to user {user_id}: {e}")
                db.rollback()
                return None

    def get_user_roles(self, user_id: str, valid_only: bool = True) -> List[UserRoleModel]:
        """Get all roles assigned to a user."""
        with get_db() as db:
            try:
                query = db.query(AIAccessUserRole).filter(AIAccessUserRole.user_id == user_id)
                if valid_only:
                    now = datetime.now(timezone.utc)
                    query = query.filter(AIAccessUserRole.valid_from <= now).filter(
                        (AIAccessUserRole.valid_until == None) | (AIAccessUserRole.valid_until >= now)
                    )
                roles = query.all()
                return [UserRoleModel.model_validate(r) for r in roles]
            except Exception as e:
                log.exception(f"Error getting roles for user {user_id}: {e}")
                return []

    def revoke_user_role(self, user_id: str, role_id: str) -> bool:
        """Revoke a role from a user."""
        try:
            with get_db() as db:
                db.query(AIAccessUserRole).filter_by(user_id=user_id, role_id=role_id).delete()
                db.commit()
                return True
        except Exception as e:
            log.exception(f"Error revoking role {role_id} from user {user_id}: {e}")
            return False


class GroupRolesTable:
    """Repository for Group-Role assignments."""

    def assign_role_to_group(
        self, group_id: str, form_data: AssignRoleForm, assigner_id: str
    ) -> Optional[GroupRoleModel]:
        """Assign a role to a group."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)
                group_role = AIAccessGroupRole(
                    group_id=group_id,
                    role_id=form_data.role_id,
                    valid_from=form_data.valid_from or now,
                    valid_until=form_data.valid_until,
                    reason=form_data.reason,
                    created_at=now,
                    created_by=assigner_id,
                )
                db.add(group_role)
                db.commit()
                db.refresh(group_role)
                return GroupRoleModel.model_validate(group_role)
            except Exception as e:
                log.exception(f"Error assigning role to group {group_id}: {e}")
                db.rollback()
                return None

    def get_group_roles(self, group_id: str, valid_only: bool = True) -> List[GroupRoleModel]:
        """Get all roles assigned to a group."""
        with get_db() as db:
            try:
                query = db.query(AIAccessGroupRole).filter(AIAccessGroupRole.group_id == group_id)
                if valid_only:
                    now = datetime.now(timezone.utc)
                    query = query.filter(AIAccessGroupRole.valid_from <= now).filter(
                        (AIAccessGroupRole.valid_until == None) | (AIAccessGroupRole.valid_until >= now)
                    )
                roles = query.all()
                return [GroupRoleModel.model_validate(r) for r in roles]
            except Exception as e:
                log.exception(f"Error getting roles for group {group_id}: {e}")
                return []

    def revoke_group_role(self, group_id: str, role_id: str) -> bool:
        """Revoke a role from a group."""
        try:
            with get_db() as db:
                db.query(AIAccessGroupRole).filter_by(group_id=group_id, role_id=role_id).delete()
                db.commit()
                return True
        except Exception as e:
            log.exception(f"Error revoking role {role_id} from group {group_id}: {e}")
            return False


class AuditLogTable:
    """Repository for Audit Logs."""

    def log_event(
        self,
        event_type: str,
        event_category: str,
        action: str,
        actor_id: Optional[str] = None,
        actor_name: Optional[str] = None,
        actor_ip: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        resource_name: Optional[str] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        change_summary: Optional[str] = None,
        session_id: Optional[str] = None,
        request_id: Optional[str] = None,
        was_successful: bool = True,
        error_message: Optional[str] = None,
    ) -> Optional[AuditLogModel]:
        """Create an audit log entry."""
        with get_db() as db:
            try:
                audit = AIAccessAuditLog(
                    event_type=event_type,
                    event_category=event_category,
                    action=action,
                    actor_id=actor_id,
                    actor_name=actor_name,
                    actor_ip=actor_ip,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    resource_name=resource_name,
                    old_value=old_value,
                    new_value=new_value,
                    change_summary=change_summary,
                    session_id=session_id,
                    request_id=request_id,
                    was_successful=was_successful,
                    error_message=error_message,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(audit)
                db.commit()
                db.refresh(audit)
                return AuditLogModel.model_validate(audit)
            except Exception as e:
                log.exception(f"Error creating audit log: {e}")
                db.rollback()
                return None

    def get_audit_logs(
        self,
        limit: int = 100,
        offset: int = 0,
        event_category: Optional[str] = None,
        actor_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
    ) -> tuple[List[AuditLogModel], int]:
        """Get audit logs with optional filters. Returns (logs, total_count)."""
        with get_db() as db:
            try:
                query = db.query(AIAccessAuditLog)
                if event_category:
                    query = query.filter(AIAccessAuditLog.event_category == event_category)
                if actor_id:
                    query = query.filter(AIAccessAuditLog.actor_id == actor_id)
                if resource_type:
                    query = query.filter(AIAccessAuditLog.resource_type == resource_type)
                if resource_id:
                    query = query.filter(AIAccessAuditLog.resource_id == resource_id)

                # Get total count before pagination
                total_count = query.count()

                # Get paginated results
                logs = query.order_by(AIAccessAuditLog.created_at.desc()).limit(limit).offset(offset).all()
                return [AuditLogModel.model_validate(log) for log in logs], total_count
            except Exception as e:
                log.exception(f"Error getting audit logs: {e}")
                return [], 0


####################
# Singleton Instances
####################

AIAccessTools = ToolsTable()
AIAccessUseCases = UseCasesTable()
AIAccessRoles = RolesTable()
AIAccessPermissions = PermissionsTable()
AIAccessUserRoles = UserRolesTable()
AIAccessGroupRoles = GroupRolesTable()
AIAccessAuditLogs = AuditLogTable()
