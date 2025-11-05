"""
Admin API Router - Memory Settings Management

Provides admin-only endpoints for managing user memory mode configurations.

Endpoints:
- GET  /api/v1/admin/memory/settings - List all users with memory settings
- POST /api/v1/admin/memory/settings/{user_id} - Update single user memory mode
- POST /api/v1/admin/memory/settings/bulk - Bulk update multiple users
- GET  /api/v1/admin/memory/stats - Get memory mode statistics

Week 1: Basic implementation with user.settings updates
Week 2+: Extended with enhanced mode features
"""

import logging
from typing import Optional, List
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status

from open_webui.models.users import Users, UserModel
from open_webui.utils.auth import get_admin_user
from open_webui.utils.memory_mode import (
    MemoryMode,
    validate_mode,
    get_mode_config,
    MemoryModeConfig
)
from open_webui.services.memory_service import memory_mode_service

log = logging.getLogger(__name__)

router = APIRouter()


# ========================================================================
# Request/Response Models
# ========================================================================

class UserMemorySettings(BaseModel):
    """Memory settings for a single user."""
    mode: str  # "basic", "enhanced", or "microservice"
    auto_extraction_enabled: bool = False
    semantic_search_enabled: bool = False
    last_updated: Optional[int] = None  # timestamp


class UserMemorySettingsResponse(BaseModel):
    """Response model for a user's memory settings."""
    user_id: str
    name: str
    email: str
    role: str
    memory_mode: str
    auto_extraction_enabled: bool
    semantic_search_enabled: bool
    last_updated: Optional[int]


class UpdateUserMemorySettingsRequest(BaseModel):
    """Request to update a single user's memory settings."""
    mode: str
    auto_extraction_enabled: Optional[bool] = None
    semantic_search_enabled: Optional[bool] = None


class BulkUpdateMemorySettingsRequest(BaseModel):
    """Request to update multiple users' memory settings."""
    user_ids: List[str]
    mode: str
    auto_extraction_enabled: Optional[bool] = None
    semantic_search_enabled: Optional[bool] = None


class MemoryModeStatsResponse(BaseModel):
    """Statistics about memory mode usage."""
    total_users: int
    basic_count: int
    enhanced_count: int
    microservice_count: int
    unconfigured_count: int


class MemoryModeInfo(BaseModel):
    """Information about a memory mode."""
    mode: str
    name: str
    description: str
    icon: str
    implemented: bool
    features: List[str]
    min_users: int
    max_users: Optional[int]
    recommended_for: List[str]


class MemoryModesResponse(BaseModel):
    """Response with all available memory modes."""
    modes: List[MemoryModeInfo]


# ========================================================================
# Helper Functions
# ========================================================================

def _extract_memory_settings(user: UserModel) -> UserMemorySettingsResponse:
    """
    Extract memory settings from user model.

    Args:
        user: UserModel object

    Returns:
        UserMemorySettingsResponse with parsed settings
    """
    # Parse user settings
    settings = user.settings if user.settings else {}
    memory_settings = settings.get("memory", {}) if isinstance(settings, dict) else {}

    return UserMemorySettingsResponse(
        user_id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        memory_mode=memory_settings.get("mode", "basic"),
        auto_extraction_enabled=memory_settings.get("auto_extraction_enabled", False),
        semantic_search_enabled=memory_settings.get("semantic_search_enabled", False),
        last_updated=memory_settings.get("last_updated")
    )


def _update_user_memory_settings(
    user_id: str,
    mode: str,
    auto_extraction_enabled: Optional[bool] = None,
    semantic_search_enabled: Optional[bool] = None
) -> Optional[UserModel]:
    """
    Update user's memory settings in database.

    Args:
        user_id: User ID to update
        mode: Memory mode ("basic", "enhanced", "microservice")
        auto_extraction_enabled: Enable auto fact extraction (optional)
        semantic_search_enabled: Enable semantic search (optional)

    Returns:
        Updated UserModel or None if failed
    """
    import time

    # Validate mode
    validated_mode = validate_mode(mode)
    if validated_mode is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid memory mode: {mode}. Must be basic, enhanced, or microservice"
        )

    # Get current user
    user = Users.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User not found: {user_id}"
        )

    # Get current settings
    current_settings = user.settings if user.settings else {}
    current_memory = current_settings.get("memory", {}) if isinstance(current_settings, dict) else {}

    # Build new memory settings
    new_memory_settings = {
        "mode": validated_mode.value,
        "last_updated": int(time.time())
    }

    # Update optional flags (preserve existing if not provided)
    if auto_extraction_enabled is not None:
        new_memory_settings["auto_extraction_enabled"] = auto_extraction_enabled
    else:
        new_memory_settings["auto_extraction_enabled"] = current_memory.get("auto_extraction_enabled", False)

    if semantic_search_enabled is not None:
        new_memory_settings["semantic_search_enabled"] = semantic_search_enabled
    else:
        new_memory_settings["semantic_search_enabled"] = current_memory.get("semantic_search_enabled", False)

    # Update user settings
    updated_user = Users.update_user_settings_by_id(
        user_id,
        {"memory": new_memory_settings}
    )

    if updated_user:
        # Invalidate cache in memory service
        memory_mode_service.invalidate_cache(user_id)
        log.info(f"Updated memory mode for user {user_id} to {validated_mode.value}")

    return updated_user


# ========================================================================
# API Endpoints
# ========================================================================

@router.get("/memory/modes", response_model=MemoryModesResponse)
async def get_memory_modes(
    user=Depends(get_admin_user)
):
    """
    Get all available memory modes with their configurations.

    This endpoint provides metadata about each memory mode including:
    - Features available
    - Implementation status
    - Recommended user counts
    - Use case descriptions

    Returns:
        List of memory mode configurations
    """
    modes = []

    for mode_value, config in MemoryModeConfig.get_all_modes().items():
        modes.append(MemoryModeInfo(
            mode=mode_value,
            name=config["name"],
            description=config["description"],
            icon=config["icon"],
            implemented=config["implemented"],
            features=config["features"],
            min_users=config["min_users"],
            max_users=config["max_users"],
            recommended_for=config["recommended_for"]
        ))

    return MemoryModesResponse(modes=modes)


@router.get("/memory/settings", response_model=List[UserMemorySettingsResponse])
async def get_all_user_memory_settings(
    user=Depends(get_admin_user)
):
    """
    Get memory settings for all users.

    Returns a list of all users with their current memory mode configurations.
    Used by the admin UI to display the user table.

    Returns:
        List of UserMemorySettingsResponse objects
    """
    # Fetch all users
    users_data = Users.get_users()
    users = users_data.get("users", [])

    # Extract memory settings for each user
    result = []
    for user_obj in users:
        result.append(_extract_memory_settings(user_obj))

    log.info(f"Fetched memory settings for {len(result)} users")
    return result


@router.post("/memory/settings/{user_id}", response_model=UserMemorySettingsResponse)
async def update_user_memory_settings(
    user_id: str,
    request: UpdateUserMemorySettingsRequest,
    user=Depends(get_admin_user)
):
    """
    Update memory mode settings for a single user.

    Args:
        user_id: User ID to update
        request: New memory settings

    Returns:
        Updated UserMemorySettingsResponse

    Raises:
        404: User not found
        400: Invalid memory mode
    """
    updated_user = _update_user_memory_settings(
        user_id=user_id,
        mode=request.mode,
        auto_extraction_enabled=request.auto_extraction_enabled,
        semantic_search_enabled=request.semantic_search_enabled
    )

    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user memory settings"
        )

    return _extract_memory_settings(updated_user)


@router.post("/memory/settings/bulk")
async def bulk_update_memory_settings(
    request: BulkUpdateMemorySettingsRequest,
    user=Depends(get_admin_user)
):
    """
    Bulk update memory settings for multiple users.

    Args:
        request: Bulk update request with user IDs and new settings

    Returns:
        Summary of update results

    Example:
        POST /api/v1/admin/memory/settings/bulk
        {
            "user_ids": ["user-1", "user-2", "user-3"],
            "mode": "enhanced",
            "auto_extraction_enabled": true
        }
    """
    success_count = 0
    failed_count = 0
    errors = []

    for user_id in request.user_ids:
        try:
            _update_user_memory_settings(
                user_id=user_id,
                mode=request.mode,
                auto_extraction_enabled=request.auto_extraction_enabled,
                semantic_search_enabled=request.semantic_search_enabled
            )
            success_count += 1
        except Exception as e:
            failed_count += 1
            errors.append({
                "user_id": user_id,
                "error": str(e)
            })
            log.error(f"Failed to update user {user_id}: {e}")

    log.info(f"Bulk update: {success_count} succeeded, {failed_count} failed")

    return {
        "success_count": success_count,
        "failed_count": failed_count,
        "errors": errors
    }


@router.get("/memory/stats", response_model=MemoryModeStatsResponse)
async def get_memory_stats(
    user=Depends(get_admin_user)
):
    """
    Get statistics about memory mode usage across all users.

    Returns counts of users in each memory mode. Used for the
    admin dashboard stats display.

    Returns:
        MemoryModeStatsResponse with counts per mode
    """
    # Fetch all users
    users_data = Users.get_users()
    users = users_data.get("users", [])

    total_users = len(users)
    basic_count = 0
    enhanced_count = 0
    microservice_count = 0
    unconfigured_count = 0

    for user_obj in users:
        settings = user_obj.settings if user_obj.settings else {}
        memory_settings = settings.get("memory", {}) if isinstance(settings, dict) else {}
        mode = memory_settings.get("mode", None)

        if mode == "basic":
            basic_count += 1
        elif mode == "enhanced":
            enhanced_count += 1
        elif mode == "microservice":
            microservice_count += 1
        else:
            unconfigured_count += 1

    return MemoryModeStatsResponse(
        total_users=total_users,
        basic_count=basic_count,
        enhanced_count=enhanced_count,
        microservice_count=microservice_count,
        unconfigured_count=unconfigured_count
    )
