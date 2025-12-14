"""
Prompt Templates - Reusable system prompts with icon gallery

This extends the existing Prompt model to support:
- Icon/image representation
- Group-based sharing with granular permissions
- Usage tracking
- Template gallery view

Related tables:
- prompt_templates
- prompt_template_group_permissions
"""

import logging
import time
import uuid
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    BigInteger,
    Column,
    String,
    Text,
    Integer,
    Boolean,
    ForeignKey,
    Table,
)
from sqlalchemy.orm import relationship

from open_webui.internal.db import Base, get_db
from open_webui.env import SRC_LOG_LEVELS
from open_webui.models.groups import Groups, GroupModel
from open_webui.models.users import Users, UserResponse

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])

####################
# DB Schema
####################


class PromptTemplate(Base):
    """Reusable system prompt templates with icons"""

    __tablename__ = "prompt_template"

    id = Column(String, primary_key=True)
    owner_id = Column(String, ForeignKey("user.id"), nullable=False)

    # Content
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(255), nullable=True)  # Emoji or image URL
    system_prompt = Column(Text, nullable=False)

    # Metadata
    usage_count = Column(Integer, default=0)
    created_at = Column(BigInteger)
    updated_at = Column(BigInteger)


class PromptTemplateGroupPermission(Base):
    """RBAC: Prompt Template → Group permissions"""

    __tablename__ = "prompt_template_group_permission"

    prompt_template_id = Column(
        String, ForeignKey("prompt_template.id", ondelete="CASCADE"), primary_key=True
    )
    group_id = Column(String, ForeignKey("group.id", ondelete="CASCADE"), primary_key=True)

    # Permission flags
    can_view = Column(Boolean, default=True)
    can_use = Column(Boolean, default=True)
    can_edit = Column(Boolean, default=False)
    can_delete = Column(Boolean, default=False)

    granted_at = Column(BigInteger)


####################
# Pydantic Models
####################


class PromptTemplateModel(BaseModel):
    """Prompt template data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_id: str
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    system_prompt: str
    usage_count: int = 0
    created_at: int
    updated_at: int


class PromptTemplatePermissions(BaseModel):
    """Permission flags for a template"""

    can_view: bool = True
    can_use: bool = True
    can_edit: bool = False
    can_delete: bool = False


class PromptTemplateGroupPermissionModel(BaseModel):
    """Group permission model"""

    model_config = ConfigDict(from_attributes=True)

    prompt_template_id: str
    group_id: str
    can_view: bool = True
    can_use: bool = True
    can_edit: bool = False
    can_delete: bool = False
    granted_at: int


class PromptTemplateWithGroups(PromptTemplateModel):
    """Template with group information"""

    groups: List[Dict[str, Any]] = []  # [{id, name, permissions}]
    permissions: PromptTemplatePermissions = Field(
        default_factory=PromptTemplatePermissions
    )
    owner: Optional[UserResponse] = None


####################
# Forms
####################


class PromptTemplateForm(BaseModel):
    """Create/Update form"""

    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    icon: Optional[str] = None
    system_prompt: str = Field(..., min_length=1)
    groups: Optional[List[Dict[str, Any]]] = None  # [{group_id, permissions}]


class PromptTemplateUpdateForm(BaseModel):
    """Partial update form"""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    icon: Optional[str] = None
    system_prompt: Optional[str] = Field(None, min_length=1)
    groups: Optional[List[Dict[str, Any]]] = None


####################
# Table Operations
####################


class PromptTemplatesTable:
    """Database operations for prompt templates"""

    def _can_user_access(
        self, user_id: str, template_id: str, permission: str = "view"
    ) -> bool:
        """
        Check if user has permission to access template

        Args:
            user_id: User ID
            template_id: Template ID
            permission: 'view', 'use', 'edit', 'delete'

        Returns:
            True if user has permission, False otherwise
        """
        with get_db() as db:
            # Check if user is owner
            template = (
                db.query(PromptTemplate)
                .filter_by(id=template_id, owner_id=user_id)
                .first()
            )
            if template:
                return True  # Owner has all permissions

            # Check via group membership
            user_groups = Groups.get_groups_by_member_id(user_id)
            user_group_ids = [g.id for g in user_groups]

            if not user_group_ids:
                return False

            # Check if user's groups have permission
            perms = (
                db.query(PromptTemplateGroupPermission)
                .filter(
                    PromptTemplateGroupPermission.prompt_template_id == template_id,
                    PromptTemplateGroupPermission.group_id.in_(user_group_ids),
                )
                .all()
            )

            for perm in perms:
                if permission == "view" and perm.can_view:
                    return True
                elif permission == "use" and perm.can_use:
                    return True
                elif permission == "edit" and perm.can_edit:
                    return True
                elif permission == "delete" and perm.can_delete:
                    return True

            return False

    def insert_new_template(
        self, user_id: str, form_data: PromptTemplateForm
    ) -> Optional[PromptTemplateWithGroups]:
        """Create new prompt template"""
        with get_db() as db:
            template_id = str(uuid.uuid4())
            now = int(time.time())

            template = PromptTemplate(
                id=template_id,
                owner_id=user_id,
                name=form_data.name,
                description=form_data.description,
                icon=form_data.icon or "📝",
                system_prompt=form_data.system_prompt,
                usage_count=0,
                created_at=now,
                updated_at=now,
            )

            try:
                db.add(template)
                db.commit()

                # Add group permissions
                if form_data.groups:
                    for group_data in form_data.groups:
                        group_id = group_data.get("group_id")
                        permissions = group_data.get("permissions", {})

                        perm = PromptTemplateGroupPermission(
                            prompt_template_id=template_id,
                            group_id=group_id,
                            can_view=permissions.get("can_view", True),
                            can_use=permissions.get("can_use", True),
                            can_edit=permissions.get("can_edit", False),
                            can_delete=permissions.get("can_delete", False),
                            granted_at=now,
                        )
                        db.add(perm)

                    db.commit()

                db.refresh(template)
                return self.get_template_by_id(template_id, user_id)

            except Exception as e:
                log.exception(f"Error creating prompt template: {e}")
                db.rollback()
                return None

    def get_template_by_id(
        self, template_id: str, user_id: str
    ) -> Optional[PromptTemplateWithGroups]:
        """Get template by ID (with permission check)"""
        if not self._can_user_access(user_id, template_id, "view"):
            return None

        with get_db() as db:
            template = db.query(PromptTemplate).filter_by(id=template_id).first()

            if not template:
                return None

            # Get owner info
            owner = Users.get_user_by_id(template.owner_id)

            # Get group permissions
            perms = (
                db.query(PromptTemplateGroupPermission)
                .filter_by(prompt_template_id=template_id)
                .all()
            )

            groups_data = []
            for perm in perms:
                group = Groups.get_group_by_id(perm.group_id)
                if group:
                    groups_data.append(
                        {
                            "id": group.id,
                            "name": group.name,
                            "permissions": {
                                "can_view": perm.can_view,
                                "can_use": perm.can_use,
                                "can_edit": perm.can_edit,
                                "can_delete": perm.can_delete,
                            },
                        }
                    )

            # Determine user's permissions
            is_owner = template.owner_id == user_id
            user_permissions = PromptTemplatePermissions(
                can_view=True,
                can_use=is_owner or any(p.can_use for p in perms),
                can_edit=is_owner or any(p.can_edit for p in perms),
                can_delete=is_owner or any(p.can_delete for p in perms),
            )

            return PromptTemplateWithGroups(
                **PromptTemplateModel.model_validate(template).model_dump(),
                groups=groups_data,
                permissions=user_permissions,
                owner=owner,
            )

    def get_templates_by_user_id(
        self, user_id: str
    ) -> List[PromptTemplateWithGroups]:
        """Get all templates user can access (owned + shared)"""
        with get_db() as db:
            # Get user's groups
            user_groups = Groups.get_groups_by_member_id(user_id)
            user_group_ids = [g.id for g in user_groups]

            # Get owned templates
            owned = db.query(PromptTemplate).filter_by(owner_id=user_id).all()

            # Get shared templates via groups
            shared_ids = []
            if user_group_ids:
                perms = (
                    db.query(PromptTemplateGroupPermission)
                    .filter(
                        PromptTemplateGroupPermission.group_id.in_(user_group_ids),
                        PromptTemplateGroupPermission.can_view == True,
                    )
                    .all()
                )
                shared_ids = [p.prompt_template_id for p in perms]

            shared = []
            if shared_ids:
                shared = (
                    db.query(PromptTemplate)
                    .filter(PromptTemplate.id.in_(shared_ids))
                    .all()
                )

            # Combine and deduplicate
            all_templates = {t.id: t for t in (list(owned) + list(shared))}

            # Build response with full details
            result = []
            for template in all_templates.values():
                template_with_groups = self.get_template_by_id(template.id, user_id)
                if template_with_groups:
                    result.append(template_with_groups)

            # Sort by usage_count desc, then name asc
            result.sort(key=lambda t: (-t.usage_count, t.name))

            return result

    def update_template_by_id(
        self, template_id: str, user_id: str, form_data: PromptTemplateUpdateForm
    ) -> Optional[PromptTemplateWithGroups]:
        """Update template (requires edit permission)"""
        if not self._can_user_access(user_id, template_id, "edit"):
            return None

        with get_db() as db:
            template = db.query(PromptTemplate).filter_by(id=template_id).first()

            if not template:
                return None

            try:
                # Update fields
                if form_data.name is not None:
                    template.name = form_data.name
                if form_data.description is not None:
                    template.description = form_data.description
                if form_data.icon is not None:
                    template.icon = form_data.icon
                if form_data.system_prompt is not None:
                    template.system_prompt = form_data.system_prompt

                template.updated_at = int(time.time())

                # Update group permissions
                if form_data.groups is not None:
                    # Remove existing permissions
                    db.query(PromptTemplateGroupPermission).filter_by(
                        prompt_template_id=template_id
                    ).delete()

                    # Add new permissions
                    for group_data in form_data.groups:
                        group_id = group_data.get("group_id")
                        permissions = group_data.get("permissions", {})

                        perm = PromptTemplateGroupPermission(
                            prompt_template_id=template_id,
                            group_id=group_id,
                            can_view=permissions.get("can_view", True),
                            can_use=permissions.get("can_use", True),
                            can_edit=permissions.get("can_edit", False),
                            can_delete=permissions.get("can_delete", False),
                            granted_at=int(time.time()),
                        )
                        db.add(perm)

                db.commit()
                db.refresh(template)

                return self.get_template_by_id(template_id, user_id)

            except Exception as e:
                log.exception(f"Error updating prompt template: {e}")
                db.rollback()
                return None

    def delete_template_by_id(self, template_id: str, user_id: str) -> bool:
        """Delete template (requires delete permission or ownership)"""
        if not self._can_user_access(user_id, template_id, "delete"):
            return False

        with get_db() as db:
            try:
                # Delete permissions first (cascade should handle this, but explicit is better)
                db.query(PromptTemplateGroupPermission).filter_by(
                    prompt_template_id=template_id
                ).delete()

                # Delete template
                db.query(PromptTemplate).filter_by(id=template_id).delete()

                db.commit()
                return True

            except Exception as e:
                log.exception(f"Error deleting prompt template: {e}")
                db.rollback()
                return False

    def increment_usage_count(self, template_id: str) -> bool:
        """Track template usage"""
        with get_db() as db:
            try:
                template = db.query(PromptTemplate).filter_by(id=template_id).first()

                if not template:
                    return False

                template.usage_count += 1
                template.updated_at = int(time.time())

                db.commit()
                return True

            except Exception as e:
                log.exception(f"Error incrementing usage count: {e}")
                db.rollback()
                return False


PromptTemplates = PromptTemplatesTable()
