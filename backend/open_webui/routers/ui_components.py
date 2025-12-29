"""
UI Components Router - API endpoints for managing WebUIGrid/WebUITreeGrid configurations

Provides CRUD operations for UI component settings stored in database.
Admin users can customize default props, themes, and features.
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from open_webui.models.ui_components import (
    UIComponents,
    UIComponentModel,
    UIComponentForm,
)
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.env import SRC_LOG_LEVELS


log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MAIN"])


router = APIRouter()


############################
# Public Endpoints (No Auth)
############################


@router.get("/public/enabled", response_model=List[UIComponentModel])
async def get_enabled_ui_components_public():
    """
    Get all enabled UI components.
    Public endpoint - no authentication required.
    Used by frontend Chat/Trilium to load component configurations.
    """
    return UIComponents.get_enabled_components()


@router.get("/public/type/{component_type}", response_model=UIComponentModel)
async def get_ui_component_by_type_public(component_type: str):
    """
    Get a UI component by its type (content-table, content-code, etc.)
    Public endpoint - no authentication required.
    """
    component = UIComponents.get_component_by_type(component_type)
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component of type '{component_type}' not found"
        )

    if not component.enabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component not found or disabled"
        )

    return component


############################
# Seed Default Components
############################


@router.post("/seed", response_model=dict)
async def seed_default_components(user=Depends(get_admin_user)):
    """
    Seed default system components (WebUIGrid, WebUITreeGrid, Content Renderer) if they don't exist.
    This is typically called on first setup.
    """
    count = UIComponents.seed_default_components()
    return {"success": True, "seeded_count": count}


############################
# Get All Components
############################


@router.get("/", response_model=List[UIComponentModel])
async def get_ui_components(user=Depends(get_verified_user)):
    """
    Get all UI components.
    Returns all components for admin users, only enabled for regular users.
    """
    if user.role == "admin":
        return UIComponents.get_all_components()
    else:
        return UIComponents.get_enabled_components()


############################
# Get Component by ID
############################


@router.get("/{id}", response_model=UIComponentModel)
async def get_ui_component_by_id(id: str, user=Depends(get_verified_user)):
    """
    Get a specific UI component by ID.
    """
    component = UIComponents.get_component_by_id(id)
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component not found"
        )

    # Non-admin users can only see enabled components
    if user.role != "admin" and not component.enabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component not found"
        )

    return component


############################
# Get Component by Type
############################


@router.get("/type/{component_type}", response_model=UIComponentModel)
async def get_ui_component_by_type(component_type: str, user=Depends(get_verified_user)):
    """
    Get a UI component by its type (grid, treegrid, etc.)
    Useful for frontend to load component configuration.
    """
    component = UIComponents.get_component_by_type(component_type)
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component of type '{component_type}' not found"
        )

    if user.role != "admin" and not component.enabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component not found"
        )

    return component


############################
# Create Component
############################


@router.post("/", response_model=UIComponentModel)
async def create_ui_component(form_data: UIComponentForm, user=Depends(get_admin_user)):
    """
    Create a new UI component configuration.
    Admin only.
    """
    component = UIComponents.insert_new_component(form_data)
    if not component:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create component"
        )

    return component


############################
# Update Component
############################


@router.put("/{id}", response_model=UIComponentModel)
async def update_ui_component(id: str, form_data: UIComponentForm, user=Depends(get_admin_user)):
    """
    Update an existing UI component configuration.
    Admin only.
    """
    component = UIComponents.update_component_by_id(id, form_data)
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component not found"
        )

    return component


############################
# Update Component Props Only
############################


@router.patch("/{id}/props", response_model=UIComponentModel)
async def update_ui_component_props(id: str, default_props: dict, user=Depends(get_admin_user)):
    """
    Update only the default_props of a component.
    Useful for quick property adjustments from admin UI.
    """
    component = UIComponents.update_component_props(id, default_props)
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component not found"
        )

    return component


############################
# Update Component Theme Only
############################


@router.patch("/{id}/theme", response_model=UIComponentModel)
async def update_ui_component_theme(id: str, theme_config: dict, user=Depends(get_admin_user)):
    """
    Update only the theme_config of a component.
    Useful for quick theme adjustments from admin UI.
    """
    component = UIComponents.update_component_theme(id, theme_config)
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component not found"
        )

    return component


############################
# Toggle Component Enabled
############################


@router.post("/{id}/toggle", response_model=UIComponentModel)
async def toggle_ui_component_enabled(id: str, user=Depends(get_admin_user)):
    """
    Toggle the enabled status of a component.
    Admin only.
    """
    component = UIComponents.toggle_component_enabled(id)
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Component not found"
        )

    return component


############################
# Delete Component
############################


@router.delete("/{id}")
async def delete_ui_component(id: str, user=Depends(get_admin_user)):
    """
    Delete a UI component.
    Admin only. System components cannot be deleted.
    """
    success = UIComponents.delete_component_by_id(id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete component. It may be a system component or not found."
        )

    return {"success": True}
