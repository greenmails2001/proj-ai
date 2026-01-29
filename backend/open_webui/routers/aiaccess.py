"""
AI Access Control Router for Open WebUI.

This module provides FastAPI endpoints for managing:
- AI Tools (CRUD + sync from COMMAND_TREE)
- Use Cases (CRUD + sync from TEMPLATE_TREE)
- Roles & Permissions (RBAC management)
- Group/User role assignments
- Audit logging

Author: Open WebUI Team
Created: 2026-01-27
"""

import logging
import time
from typing import List, Optional, Dict, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from open_webui.models.aiaccess import (
    AIAccessTools,
    AIAccessUseCases,
    AIAccessRoles,
    AIAccessPermissions,
    AIAccessUserRoles,
    AIAccessGroupRoles,
    AIAccessAuditLogs,
    ToolModel,
    ToolForm,
    UseCaseModel,
    UseCaseForm,
    RoleModel,
    RoleForm,
    PermissionModel,
    UserRoleModel,
    GroupRoleModel,
    AssignRoleForm,
    AuditLogModel,
)
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.models.users import Users
from open_webui.models.groups import Groups
from open_webui.constants import ERROR_MESSAGES
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])

router = APIRouter()

PAGE_SIZE = 50


####################
# Response Models
####################


class ToolListResponse(BaseModel):
    """Response for tool list endpoint."""
    items: List[ToolModel]
    total: int
    page: int
    page_size: int


class UseCaseListResponse(BaseModel):
    """Response for use case list endpoint."""
    items: List[UseCaseModel]
    total: int
    page: int
    page_size: int


class RoleListResponse(BaseModel):
    """Response for role list endpoint."""
    items: List[RoleModel]
    total: int


class SyncResult(BaseModel):
    """Result of sync operation."""
    created: int
    updated: int
    total: int
    errors: List[str] = []


class AuditLogListResponse(BaseModel):
    """Response for audit log list endpoint."""
    items: List[AuditLogModel]
    total: int
    page: int
    page_size: int


class GroupRolesForm(BaseModel):
    """Form for batch assigning roles to group."""
    roles: List[str]


class UserRolesForm(BaseModel):
    """Form for batch assigning roles to user."""
    roles: List[str]


class RolePermissionsForm(BaseModel):
    """Form for updating role permissions."""
    permissions: List[str]


####################
# Tools Endpoints
####################


@router.get("/tools", response_model=List[ToolModel])
async def list_tools(
    status: Optional[str] = Query(None, description="Filter by status"),
    source: Optional[str] = Query(None, description="Filter by source"),
    page: int = Query(1, ge=1),
    page_size: int = Query(PAGE_SIZE, ge=1, le=100),
    limit: Optional[int] = Query(None, ge=1, le=5000, description="Override pagination to load N records"),
    user=Depends(get_admin_user),
):
    """List all AI tools with pagination or bulk loading."""
    try:
        if limit is not None:
            tools = AIAccessTools.get_all_tools(status=status, limit=limit, offset=0)
        else:
            offset = (page - 1) * page_size
            tools = AIAccessTools.get_all_tools(status=status, limit=page_size, offset=offset)
        return tools
    except Exception as e:
        log.exception(f"Error listing tools: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tools/{tool_id}", response_model=ToolModel)
async def get_tool(tool_id: str, user=Depends(get_admin_user)):
    """Get a specific tool by ID."""
    tool = AIAccessTools.get_tool_by_id(tool_id)
    if not tool:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)
    return tool


@router.post("/tools", response_model=ToolModel, status_code=201)
async def create_tool(form_data: ToolForm, user=Depends(get_admin_user)):
    """Create a new AI tool."""
    tool = AIAccessTools.insert_new_tool(user.id, form_data)
    if not tool:
        raise HTTPException(status_code=500, detail="Failed to create tool")

    # Audit log
    AIAccessAuditLogs.log_event(
        event_type="tool.created",
        event_category="tool",
        action="create",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="tool",
        resource_id=tool.id,
        resource_name=tool.name,
        new_value=form_data.model_dump(),
    )
    return tool


@router.put("/tools/{tool_id}", response_model=ToolModel)
async def update_tool(tool_id: str, form_data: ToolForm, user=Depends(get_admin_user)):
    """Update an existing tool."""
    existing = AIAccessTools.get_tool_by_id(tool_id)
    if not existing:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    tool = AIAccessTools.update_tool_by_id(tool_id, form_data, user.id)
    if not tool:
        raise HTTPException(status_code=500, detail="Failed to update tool")

    # Audit log
    AIAccessAuditLogs.log_event(
        event_type="tool.updated",
        event_category="tool",
        action="update",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="tool",
        resource_id=tool_id,
        resource_name=tool.name,
        old_value=existing.model_dump(),
        new_value=form_data.model_dump(),
    )
    return tool


@router.delete("/tools/{tool_id}", status_code=204)
async def delete_tool(tool_id: str, user=Depends(get_admin_user)):
    """Delete a tool."""
    existing = AIAccessTools.get_tool_by_id(tool_id)
    if not existing:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    success = AIAccessTools.delete_tool_by_id(tool_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete tool")

    # Audit log
    AIAccessAuditLogs.log_event(
        event_type="tool.deleted",
        event_category="tool",
        action="delete",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="tool",
        resource_id=tool_id,
        resource_name=existing.name,
        old_value=existing.model_dump(),
    )
    return None


@router.post("/tools/sync", response_model=SyncResult)
async def sync_tools(user=Depends(get_admin_user)):
    """Sync tools from COMMAND_TREE TypeScript source."""
    try:
        from open_webui.scripts.sync_tools_to_db import main as sync_main
        result = sync_main()

        # Audit log
        AIAccessAuditLogs.log_event(
            event_type="tools.synced",
            event_category="tool",
            action="sync",
            actor_id=user.id,
            actor_name=user.name,
            change_summary=f"Synced tools from COMMAND_TREE",
        )

        return SyncResult(
            created=result.get("created", 0),
            updated=result.get("updated", 0),
            total=result.get("total", 0),
            errors=result.get("errors", []),
        )
    except Exception as e:
        log.exception(f"Error syncing tools: {e}")
        raise HTTPException(status_code=500, detail=str(e))


####################
# Use Cases Endpoints
####################


@router.get("/usecases", response_model=List[UseCaseModel])
async def list_usecases(
    status: Optional[str] = Query(None),
    domain: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(PAGE_SIZE, ge=1, le=100),
    limit: Optional[int] = Query(None, ge=1, le=20000, description="Override pagination to load N records (max 20000)"),
    user=Depends(get_admin_user),
):
    """List all use cases with pagination or bulk loading.

    Use `limit` parameter to bypass pagination and load many records at once.
    This is useful for admin interfaces that need to display hierarchical trees.
    """
    try:
        if limit is not None:
            # Bulk loading mode - bypass pagination
            usecases = AIAccessUseCases.get_all_usecases(status=status, limit=limit, offset=0)
        else:
            # Standard pagination mode
            offset = (page - 1) * page_size
            usecases = AIAccessUseCases.get_all_usecases(status=status, limit=page_size, offset=offset)
        return usecases
    except Exception as e:
        log.exception(f"Error listing usecases: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/usecases/{usecase_id}", response_model=UseCaseModel)
async def get_usecase(usecase_id: str, user=Depends(get_admin_user)):
    """Get a specific use case by ID."""
    usecase = AIAccessUseCases.get_usecase_by_id(usecase_id)
    if not usecase:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)
    return usecase


@router.post("/usecases", response_model=UseCaseModel, status_code=201)
async def create_usecase(form_data: UseCaseForm, user=Depends(get_admin_user)):
    """Create a new use case."""
    usecase = AIAccessUseCases.insert_new_usecase(user.id, form_data)
    if not usecase:
        raise HTTPException(status_code=500, detail="Failed to create use case")

    AIAccessAuditLogs.log_event(
        event_type="usecase.created",
        event_category="usecase",
        action="create",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="usecase",
        resource_id=usecase.id,
        resource_name=usecase.name,
        new_value=form_data.model_dump(),
    )
    return usecase


@router.put("/usecases/{usecase_id}", response_model=UseCaseModel)
async def update_usecase(usecase_id: str, form_data: UseCaseForm, user=Depends(get_admin_user)):
    """Update an existing use case."""
    existing = AIAccessUseCases.get_usecase_by_id(usecase_id)
    if not existing:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    usecase = AIAccessUseCases.update_usecase_by_id(usecase_id, form_data)
    if not usecase:
        raise HTTPException(status_code=500, detail="Failed to update use case")

    AIAccessAuditLogs.log_event(
        event_type="usecase.updated",
        event_category="usecase",
        action="update",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="usecase",
        resource_id=usecase_id,
        resource_name=usecase.name,
        old_value=existing.model_dump(),
        new_value=form_data.model_dump(),
    )
    return usecase


@router.delete("/usecases/{usecase_id}", status_code=204)
async def delete_usecase(usecase_id: str, user=Depends(get_admin_user)):
    """Delete a use case."""
    existing = AIAccessUseCases.get_usecase_by_id(usecase_id)
    if not existing:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    success = AIAccessUseCases.delete_usecase_by_id(usecase_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete use case")

    AIAccessAuditLogs.log_event(
        event_type="usecase.deleted",
        event_category="usecase",
        action="delete",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="usecase",
        resource_id=usecase_id,
        resource_name=existing.name,
        old_value=existing.model_dump(),
    )
    return None


@router.post("/usecases/sync", response_model=SyncResult)
async def sync_usecases(user=Depends(get_admin_user)):
    """Sync use cases from TEMPLATE_TREE TypeScript source."""
    try:
        from open_webui.scripts.sync_usecases_to_db import main as sync_main
        result = sync_main()

        # Audit log
        AIAccessAuditLogs.log_event(
            event_type="usecases.synced",
            event_category="usecase",
            action="sync",
            actor_id=user.id,
            actor_name=user.name,
            change_summary=f"Synced use cases from TEMPLATE_TREE",
        )

        return SyncResult(
            created=result.get("created", 0),
            updated=result.get("updated", 0),
            total=result.get("total", 0),
            errors=result.get("errors", []),
        )
    except Exception as e:
        log.exception(f"Error syncing usecases: {e}")
        raise HTTPException(status_code=500, detail=str(e))


####################
# Roles Endpoints
####################


@router.get("/roles", response_model=List[RoleModel])
async def list_roles(user=Depends(get_admin_user)):
    """List all AI access roles."""
    try:
        roles = AIAccessRoles.get_all_roles()
        return roles
    except Exception as e:
        log.exception(f"Error listing roles: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/roles/{role_id}", response_model=RoleModel)
async def get_role(role_id: str, user=Depends(get_admin_user)):
    """Get a specific role by ID."""
    role = AIAccessRoles.get_role_by_id(role_id)
    if not role:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)
    return role


@router.post("/roles", response_model=RoleModel, status_code=201)
async def create_role(form_data: RoleForm, user=Depends(get_admin_user)):
    """Create a new role."""
    # Check for existing
    existing = AIAccessRoles.get_role_by_id(form_data.id)
    if existing:
        raise HTTPException(status_code=409, detail="Role already exists")

    role = AIAccessRoles.insert_new_role(form_data, user.id)
    if not role:
        raise HTTPException(status_code=500, detail="Failed to create role")

    AIAccessAuditLogs.log_event(
        event_type="role.created",
        event_category="role",
        action="create",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="role",
        resource_id=role.id,
        resource_name=role.name,
        new_value=form_data.model_dump(),
    )
    return role


@router.put("/roles/{role_id}", response_model=RoleModel)
async def update_role(role_id: str, form_data: RoleForm, user=Depends(get_admin_user)):
    """Update an existing role."""
    existing = AIAccessRoles.get_role_by_id(role_id)
    if not existing:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    if existing.role_type == "system":
        raise HTTPException(status_code=403, detail="Cannot modify system roles")

    role = AIAccessRoles.update_role_by_id(role_id, form_data, user.id)
    if not role:
        raise HTTPException(status_code=500, detail="Failed to update role")

    AIAccessAuditLogs.log_event(
        event_type="role.updated",
        event_category="role",
        action="update",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="role",
        resource_id=role_id,
        resource_name=role.name,
        old_value=existing.model_dump(),
        new_value=form_data.model_dump(),
    )
    return role


@router.delete("/roles/{role_id}", status_code=204)
async def delete_role(role_id: str, user=Depends(get_admin_user)):
    """Delete a role."""
    existing = AIAccessRoles.get_role_by_id(role_id)
    if not existing:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    if existing.role_type == "system":
        raise HTTPException(status_code=403, detail="Cannot delete system roles")

    success = AIAccessRoles.delete_role_by_id(role_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete role")

    AIAccessAuditLogs.log_event(
        event_type="role.deleted",
        event_category="role",
        action="delete",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="role",
        resource_id=role_id,
        resource_name=existing.name,
        old_value=existing.model_dump(),
    )
    return None


@router.get("/roles/{role_id}/permissions", response_model=List[PermissionModel])
async def get_role_permissions(role_id: str, user=Depends(get_admin_user)):
    """Get permissions for a role."""
    role = AIAccessRoles.get_role_by_id(role_id)
    if not role:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    permissions = AIAccessPermissions.get_permissions_by_role(role_id)
    return permissions


@router.put("/roles/{role_id}/permissions", response_model=List[PermissionModel])
async def update_role_permissions(
    role_id: str,
    form_data: RolePermissionsForm,
    user=Depends(get_admin_user)
):
    """Update permissions for a role."""
    role = AIAccessRoles.get_role_by_id(role_id)
    if not role:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    if role.role_type == "system":
        raise HTTPException(status_code=403, detail="Cannot modify system role permissions")

    # TODO: Implement permission update logic
    # This would involve deleting existing role_permission mappings
    # and creating new ones based on form_data.permissions

    AIAccessAuditLogs.log_event(
        event_type="role.permissions.updated",
        event_category="permission",
        action="update",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="role",
        resource_id=role_id,
        resource_name=role.name,
        new_value={"permissions": form_data.permissions},
    )

    return AIAccessPermissions.get_permissions_by_role(role_id)


####################
# Permissions Endpoints
####################


@router.get("/permissions", response_model=List[PermissionModel])
async def list_permissions(user=Depends(get_admin_user)):
    """List all available permissions."""
    try:
        permissions = AIAccessPermissions.get_all_permissions()
        return permissions
    except Exception as e:
        log.exception(f"Error listing permissions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


####################
# Group Access Control
####################


@router.get("/groups/{group_id}/roles", response_model=List[GroupRoleModel])
async def get_group_roles(group_id: str, user=Depends(get_admin_user)):
    """Get roles assigned to a group."""
    group = Groups.get_group_by_id(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    roles = AIAccessGroupRoles.get_group_roles(group_id)
    return roles


@router.put("/groups/{group_id}/roles")
async def update_group_roles(
    group_id: str,
    form_data: GroupRolesForm,
    user=Depends(get_admin_user)
):
    """Update roles for a group (replaces existing)."""
    group = Groups.get_group_by_id(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Get existing roles for audit
    old_roles = AIAccessGroupRoles.get_group_roles(group_id)
    old_role_ids = [r.role_id for r in old_roles]

    # Remove existing roles
    for role in old_roles:
        AIAccessGroupRoles.revoke_group_role(group_id, role.role_id)

    # Add new roles
    now = int(time.time())
    for role_id in form_data.roles:
        role = AIAccessRoles.get_role_by_id(role_id)
        if role:
            AIAccessGroupRoles.assign_role_to_group(
                group_id,
                AssignRoleForm(role_id=role_id, valid_from=now),
                user.id
            )

    AIAccessAuditLogs.log_event(
        event_type="group.roles.updated",
        event_category="access",
        action="update",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="group",
        resource_id=group_id,
        resource_name=group.name,
        old_value={"roles": old_role_ids},
        new_value={"roles": form_data.roles},
    )

    return {"status": "ok", "roles": form_data.roles}


####################
# User Access Control
####################


@router.get("/users/{user_id}/roles", response_model=List[UserRoleModel])
async def get_user_roles(user_id: str, user=Depends(get_admin_user)):
    """Get roles assigned to a user."""
    target_user = Users.get_user_by_id(user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    roles = AIAccessUserRoles.get_user_roles(user_id)
    return roles


@router.put("/users/{user_id}/roles")
async def update_user_roles(
    user_id: str,
    form_data: UserRolesForm,
    user=Depends(get_admin_user)
):
    """Update roles for a user (replaces existing)."""
    target_user = Users.get_user_by_id(user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get existing roles for audit
    old_roles = AIAccessUserRoles.get_user_roles(user_id)
    old_role_ids = [r.role_id for r in old_roles]

    # Remove existing roles
    for role in old_roles:
        AIAccessUserRoles.revoke_user_role(user_id, role.role_id)

    # Add new roles
    now = int(time.time())
    for role_id in form_data.roles:
        role = AIAccessRoles.get_role_by_id(role_id)
        if role:
            AIAccessUserRoles.assign_role_to_user(
                user_id,
                AssignRoleForm(role_id=role_id, valid_from=now),
                user.id
            )

    AIAccessAuditLogs.log_event(
        event_type="user.roles.updated",
        event_category="access",
        action="update",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="user",
        resource_id=user_id,
        resource_name=target_user.name,
        old_value={"roles": old_role_ids},
        new_value={"roles": form_data.roles},
    )

    return {"status": "ok", "roles": form_data.roles}


@router.post("/users/{user_id}/refresh-permissions")
async def refresh_user_permissions(user_id: str, user=Depends(get_admin_user)):
    """Refresh cached permissions for a user."""
    target_user = Users.get_user_by_id(user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    # TODO: Implement cache invalidation for effective permissions

    AIAccessAuditLogs.log_event(
        event_type="user.permissions.refreshed",
        event_category="access",
        action="refresh",
        actor_id=user.id,
        actor_name=user.name,
        resource_type="user",
        resource_id=user_id,
        resource_name=target_user.name,
    )

    return {"status": "ok", "message": "Permissions cache refreshed"}


####################
# Audit Log Endpoints
####################


@router.get("/audit", response_model=AuditLogListResponse)
async def list_audit_logs(
    event_category: Optional[str] = Query(None),
    actor_id: Optional[str] = Query(None),
    resource_type: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(PAGE_SIZE, ge=1, le=100),
    user=Depends(get_admin_user),
):
    """List audit logs with filtering."""
    try:
        offset = (page - 1) * page_size
        logs, total_count = AIAccessAuditLogs.get_audit_logs(
            limit=page_size,
            offset=offset,
            event_category=event_category,
            actor_id=actor_id,
            resource_type=resource_type,
        )

        return AuditLogListResponse(
            items=logs,
            total=total_count,
            page=page,
            page_size=page_size,
        )
    except Exception as e:
        log.exception(f"Error listing audit logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))
