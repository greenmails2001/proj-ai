"""
Artifacts API Router

Manages artifact CRUD operations:
- List artifacts (system templates + user artifacts)
- Get single artifact
- Create artifact
- Update artifact (star, rename, edit content)
- Delete artifact
- Filter by category, tags, is_starred
- Search by name/description
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from open_webui.internal.db import get_session
from open_webui.models.artifacts import (
    Artifacts,
    ArtifactContents,
    ArtifactModel,
    ArtifactForm,
    ArtifactWithGroups,
    ArtifactContentModel,
    ArtifactContentForm,
)
from open_webui.models.users import Users
from open_webui.utils.auth import get_current_user, get_admin_user

router = APIRouter()


############################
# List Artifacts
############################


@router.get("/", response_model=List[ArtifactWithGroups])
async def list_artifacts(
    is_system: Optional[bool] = None,
    category: Optional[str] = None,
    is_starred: Optional[bool] = None,
    chat_id: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    List artifacts with filters.

    Query Parameters:
    - is_system: Filter by system templates (true) or user artifacts (false)
    - category: Filter by category (learn, life, game, creative, outdoors)
    - is_starred: Filter starred artifacts
    - chat_id: Filter by chat session
    - search: Search by name, description, tags
    - skip: Pagination offset
    - limit: Pagination limit (max 100)
    """
    artifacts = Artifacts.get_artifacts(
        db=db,
        owner_id=user.id if not is_system else None,
        is_system=is_system,
        category=category,
        is_starred=is_starred,
        chat_id=chat_id,
        search=search,
        skip=skip,
        limit=min(limit, 100),
    )
    return artifacts


############################
# Get Single Artifact
############################


@router.get("/{artifact_id}", response_model=ArtifactWithGroups)
async def get_artifact(
    artifact_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Get artifact by ID.

    Permissions:
    - System templates: Anyone can view
    - User artifacts: Only owner can view
    """
    artifact = Artifacts.get_artifact_by_id(db, artifact_id)

    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check permissions
    if not artifact.is_system and artifact.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this artifact",
        )

    # Increment usage count
    Artifacts.increment_usage(db, artifact_id)

    return artifact


############################
# Create Artifact
############################


@router.post("/", response_model=ArtifactWithGroups)
async def create_artifact(
    form_data: ArtifactForm,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Create new artifact.

    Only admins can create system templates (is_system=true).
    Regular users can only create user artifacts.
    """
    # Check permissions for system templates
    if form_data.is_system and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can create system templates",
        )

    # Create artifact
    artifact = Artifacts.insert_new_artifact(
        db=db,
        owner_id=user.id,
        form_data=form_data,
    )

    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create artifact",
        )

    return artifact


############################
# Update Artifact
############################


@router.patch("/{artifact_id}", response_model=ArtifactWithGroups)
async def update_artifact(
    artifact_id: str,
    form_data: ArtifactForm,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Update artifact.

    Permissions:
    - System templates: Only admins can update
    - User artifacts: Only owner can update
    """
    artifact = Artifacts.get_artifact_by_id(db, artifact_id)

    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check permissions
    if artifact.is_system and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update system templates",
        )

    if not artifact.is_system and artifact.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update this artifact",
        )

    # Update artifact
    updated = Artifacts.update_artifact_by_id(
        db=db,
        artifact_id=artifact_id,
        form_data=form_data,
    )

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update artifact",
        )

    return updated


############################
# Toggle Star
############################


class ToggleStarRequest(BaseModel):
    is_starred: bool = Field(..., description="Star state")


@router.post("/{artifact_id}/star", response_model=ArtifactWithGroups)
async def toggle_star(
    artifact_id: str,
    request: ToggleStarRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Toggle artifact star status.

    Only artifact owner can star/unstar.
    """
    artifact = Artifacts.get_artifact_by_id(db, artifact_id)

    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check permissions (only owner can star)
    if artifact.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to star this artifact",
        )

    # Update star status
    updated = Artifacts.toggle_star(
        db=db,
        artifact_id=artifact_id,
        is_starred=request.is_starred,
    )

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update star status",
        )

    return updated


############################
# Delete Artifact
############################


@router.delete("/{artifact_id}")
async def delete_artifact(
    artifact_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Delete artifact.

    Permissions:
    - System templates: Only admins can delete
    - User artifacts: Only owner can delete
    """
    artifact = Artifacts.get_artifact_by_id(db, artifact_id)

    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check permissions
    if artifact.is_system and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete system templates",
        )

    if not artifact.is_system and artifact.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete this artifact",
        )

    # Delete artifact
    success = Artifacts.delete_artifact_by_id(db, artifact_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete artifact",
        )

    return {"success": True, "message": "Artifact deleted successfully"}


############################
# Get Starred Artifacts
############################


@router.get("/starred/list", response_model=List[ArtifactWithGroups])
async def get_starred_artifacts(
    skip: int = 0,
    limit: int = 100,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Get user's starred artifacts.
    """
    artifacts = Artifacts.get_artifacts(
        db=db,
        owner_id=user.id,
        is_starred=True,
        skip=skip,
        limit=min(limit, 100),
    )
    return artifacts


############################
# Get Artifacts by Category
############################


@router.get("/category/{category}", response_model=List[ArtifactWithGroups])
async def get_artifacts_by_category(
    category: str,
    is_system: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Get artifacts by category.

    Categories: learn, life, game, creative, outdoors
    """
    valid_categories = ["learn", "life", "game", "creative", "outdoors"]

    if category not in valid_categories:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid category. Must be one of: {', '.join(valid_categories)}",
        )

    artifacts = Artifacts.get_artifacts(
        db=db,
        owner_id=user.id if not is_system else None,
        is_system=is_system,
        category=category,
        skip=skip,
        limit=min(limit, 100),
    )
    return artifacts


############################
# Artifact Contents (Sub-blocks)
############################


@router.get("/{artifact_id}/contents", response_model=List[ArtifactContentModel])
async def get_artifact_contents(
    artifact_id: str,
    user=Depends(get_current_user),
):
    """
    Get all contents (sub-blocks) for an artifact.
    """
    # Check if artifact exists and user has access
    artifact = Artifacts.get_artifact_by_id(artifact_id, user.id)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    return ArtifactContents.get_contents_by_artifact_id(artifact_id)


@router.post("/{artifact_id}/contents", response_model=ArtifactContentModel)
async def add_artifact_content(
    artifact_id: str,
    form_data: ArtifactContentForm,
    user=Depends(get_current_user),
):
    """
    Add a new content (sub-block) to an artifact.
    """
    # Check if artifact exists and user has access
    artifact = Artifacts.get_artifact_by_id(artifact_id, user.id)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check edit permission
    if not artifact.permissions.can_edit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to modify this artifact",
        )

    content = ArtifactContents.insert_content(artifact_id, form_data)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create content",
        )

    return content


@router.post("/{artifact_id}/contents/batch", response_model=List[ArtifactContentModel])
async def add_artifact_contents_batch(
    artifact_id: str,
    contents: List[ArtifactContentForm],
    user=Depends(get_current_user),
):
    """
    Add multiple contents (sub-blocks) to an artifact at once.
    """
    # Check if artifact exists and user has access
    artifact = Artifacts.get_artifact_by_id(artifact_id, user.id)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check edit permission
    if not artifact.permissions.can_edit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to modify this artifact",
        )

    result = ArtifactContents.insert_contents_batch(artifact_id, contents)
    return result


@router.get("/{artifact_id}/contents/{content_id}", response_model=ArtifactContentModel)
async def get_artifact_content(
    artifact_id: str,
    content_id: str,
    user=Depends(get_current_user),
):
    """
    Get a specific content (sub-block) by ID.
    """
    # Check if artifact exists and user has access
    artifact = Artifacts.get_artifact_by_id(artifact_id, user.id)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    content = ArtifactContents.get_content_by_id(content_id)
    if not content or content.artifact_id != artifact_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )

    return content


@router.patch("/{artifact_id}/contents/{content_id}", response_model=ArtifactContentModel)
async def update_artifact_content(
    artifact_id: str,
    content_id: str,
    form_data: ArtifactContentForm,
    user=Depends(get_current_user),
):
    """
    Update a specific content (sub-block).
    """
    # Check if artifact exists and user has access
    artifact = Artifacts.get_artifact_by_id(artifact_id, user.id)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check edit permission
    if not artifact.permissions.can_edit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to modify this artifact",
        )

    # Check content exists
    existing = ArtifactContents.get_content_by_id(content_id)
    if not existing or existing.artifact_id != artifact_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )

    content = ArtifactContents.update_content(content_id, form_data)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update content",
        )

    return content


@router.delete("/{artifact_id}/contents/{content_id}")
async def delete_artifact_content(
    artifact_id: str,
    content_id: str,
    user=Depends(get_current_user),
):
    """
    Delete a specific content (sub-block).
    """
    # Check if artifact exists and user has access
    artifact = Artifacts.get_artifact_by_id(artifact_id, user.id)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check edit permission
    if not artifact.permissions.can_edit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to modify this artifact",
        )

    # Check content exists
    existing = ArtifactContents.get_content_by_id(content_id)
    if not existing or existing.artifact_id != artifact_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )

    success = ArtifactContents.delete_content(content_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete content",
        )

    return {"success": True, "message": "Content deleted successfully"}


class ReorderContentsRequest(BaseModel):
    content_ids: List[str] = Field(..., description="Ordered list of content IDs")


@router.post("/{artifact_id}/contents/reorder")
async def reorder_artifact_contents(
    artifact_id: str,
    request: ReorderContentsRequest,
    user=Depends(get_current_user),
):
    """
    Reorder contents (sub-blocks) within an artifact.
    """
    # Check if artifact exists and user has access
    artifact = Artifacts.get_artifact_by_id(artifact_id, user.id)
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found",
        )

    # Check edit permission
    if not artifact.permissions.can_edit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to modify this artifact",
        )

    success = ArtifactContents.reorder_contents(artifact_id, request.content_ids)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reorder contents",
        )

    return {"success": True, "message": "Contents reordered successfully"}


############################
# Get Artifacts by Chat
############################


@router.get("/chat/{chat_id}/list", response_model=List[ArtifactWithGroups])
async def get_artifacts_by_chat(
    chat_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Get all artifacts for a specific chat conversation.
    """
    artifacts = Artifacts.get_artifacts(
        db=db,
        owner_id=user.id,
        chat_id=chat_id,
        skip=0,
        limit=100,
    )
    return artifacts


############################
# Get Artifacts by Project
############################


@router.get("/project/{project_id}/list", response_model=List[ArtifactWithGroups])
async def get_artifacts_by_project(
    project_id: str,
    skip: int = 0,
    limit: int = 100,
    user=Depends(get_current_user),
):
    """
    Get all artifacts for a specific project.
    """
    artifacts = Artifacts.get_artifacts_by_user_id(user.id)
    # Filter by project_id
    return [a for a in artifacts if a.project_id == project_id][skip:skip + limit]
