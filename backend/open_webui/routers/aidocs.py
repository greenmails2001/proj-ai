"""
AI-Docs Router for Open WebUI.

This module provides FastAPI endpoints for:
- Browsing document folders and files
- File content retrieval and download
- Document sync from filesystem
- Access control management
- Search functionality

Author: Open WebUI Team
Created: 2026-02-04
"""

import logging
import os
import mimetypes
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from open_webui.models.aidocs import (
    AIDocsFolders,
    AIDocsFiles,
    AIDocsAccessControl,
    AIDocsAuditLogs,
    FolderModel,
    FolderWithChildren,
    FolderTreeNode,
    FileModel,
    FileForm,
    AccessModel,
    AccessForm,
    AuditLogModel,
    SyncResult,
    SearchResult,
)
from open_webui.services.aidocs_sync import sync_docs
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.models.users import Users, UserModel
from open_webui.models.groups import Groups
from open_webui.constants import ERROR_MESSAGES
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])

router = APIRouter()

# Configuration
DOCS_ROOT = os.getenv("AIDOCS_ROOT", "/u01/apps/n9/docs")
PAGE_SIZE = 50


####################
# Response Models
####################


class FolderListResponse(BaseModel):
    """Response for folder list."""
    items: List[FolderModel]
    total: int


class FileListResponse(BaseModel):
    """Response for file list."""
    items: List[FileModel]
    total: int


class FolderDetailResponse(BaseModel):
    """Response for folder with files."""
    folder: FolderModel
    files: List[FileModel]
    subfolders: List[FolderModel]


class SearchResponse(BaseModel):
    """Response for search."""
    items: List[SearchResult]
    total: int
    query: str


class AuditLogListResponse(BaseModel):
    """Response for audit log list."""
    items: List[AuditLogModel]
    total: int
    page: int
    page_size: int


class FileContentResponse(BaseModel):
    """Response for file content (markdown, text)."""
    content: str
    mime_type: str
    file: FileModel


####################
# Helper Functions
####################


def get_user_groups(user: UserModel) -> List[str]:
    """Get group IDs for a user."""
    try:
        # Get all groups and filter by user membership
        groups = Groups.get_groups()
        user_groups = []
        for group in groups:
            if user.id in (group.user_ids or []):
                user_groups.append(group.id)
        return user_groups
    except Exception as e:
        log.warning(f"Could not get groups for user {user.id}: {e}")
        return []


def get_folder_ancestors(folder_id: str) -> List[FolderModel]:
    """Get all ancestor folders (parent, grandparent, etc.)."""
    ancestors = []
    current_id = folder_id

    while current_id:
        folder = AIDocsFolders.get_folder_by_id(current_id)
        if not folder:
            break
        if folder.parent_id:
            parent = AIDocsFolders.get_folder_by_id(folder.parent_id)
            if parent:
                ancestors.append(parent)
                current_id = parent.id
            else:
                break
        else:
            break

    return ancestors


def check_folder_access(
    folder: FolderModel,
    user: UserModel,
    level: str = "view"
) -> bool:
    """Check if user has access to folder.

    Permission inheritance: If user has access to parent folder,
    they also have access to all child folders.
    """
    # Admins have full access
    if user.role == "admin":
        return True

    # Public folders are accessible to all
    if folder.is_public:
        return True

    user_groups = get_user_groups(user)

    # Check specific access rules for this folder
    if AIDocsAccessControl.check_access(
        resource_type="folder",
        resource_id=folder.id,
        user_id=user.id,
        user_groups=user_groups,
        required_level=level,
    ):
        return True

    # Check parent folder permissions (inheritance)
    ancestors = get_folder_ancestors(folder.id)
    for ancestor in ancestors:
        # If ancestor is public, grant access
        if ancestor.is_public:
            return True
        # If user has access to ancestor, grant access to this folder
        if AIDocsAccessControl.check_access(
            resource_type="folder",
            resource_id=ancestor.id,
            user_id=user.id,
            user_groups=user_groups,
            required_level=level,
        ):
            return True

    return False


def check_file_access(
    file: FileModel,
    user: UserModel,
    level: str = "view"
) -> bool:
    """Check if user has access to file."""
    # Admins have full access
    if user.role == "admin":
        return True

    # Public files are accessible
    if file.is_public:
        return True

    # Check folder access first
    folder = AIDocsFolders.get_folder_by_id(file.folder_id)
    if folder and folder.is_public:
        return True

    # Check specific file access
    user_groups = get_user_groups(user)
    return AIDocsAccessControl.check_access(
        resource_type="file",
        resource_id=file.id,
        user_id=user.id,
        user_groups=user_groups,
        required_level=level,
    )


def get_client_ip(request: Request) -> str:
    """Get client IP from request."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


####################
# Sync Endpoints
####################


@router.post("/sync", response_model=SyncResult)
async def sync_documents(
    request: Request,
    user=Depends(get_admin_user),
):
    """Sync documents from filesystem to database.

    Scans the docs directory and updates the database with any changes.
    Only accessible to admins.
    """
    try:
        result = sync_docs(
            docs_root=DOCS_ROOT,
            user_id=user.id,
            user_name=user.name,
        )
        return result
    except Exception as e:
        log.exception(f"Error syncing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


####################
# Folder Endpoints
####################


def filter_tree_by_access(
    nodes: List[FolderTreeNode],
    user: UserModel,
    user_groups: List[str],
    parent_has_explicit_access: bool = False
) -> List[FolderTreeNode]:
    """Recursively filter folder tree based on user permissions.

    Permission inheritance rules:
    - If parent has EXPLICIT access (via access rules), children inherit
    - If parent is only PUBLIC, children do NOT inherit (each checked individually)
    - This allows private subfolders within public parents
    """
    if user.role == "admin":
        return nodes

    filtered = []
    for node in nodes:
        # Get the full folder model to check access
        folder = AIDocsFolders.get_folder_by_id(node.id)
        if not folder:
            continue

        # Check if user has EXPLICIT access (via access rules, not public)
        has_explicit_access = parent_has_explicit_access or AIDocsAccessControl.check_access(
            resource_type="folder",
            resource_id=folder.id,
            user_id=user.id,
            user_groups=user_groups,
            required_level="view",
        )

        # Folder is accessible if: public OR has explicit access
        is_accessible = folder.is_public or has_explicit_access

        if is_accessible:
            # User has access - include this node and filter children
            # Only pass explicit access (not public) to children for inheritance
            filtered_children = filter_tree_by_access(
                node.children, user, user_groups, parent_has_explicit_access=has_explicit_access
            )
            filtered_node = FolderTreeNode(
                id=node.id,
                code=node.code,
                name=node.name,
                name_vi=node.name_vi,
                icon=node.icon,
                level=node.level,
                is_session_folder=node.is_session_folder,
                file_count=node.file_count,
                children=filtered_children,
            )
            filtered.append(filtered_node)
        else:
            # User doesn't have direct access - but check if any children are accessible
            filtered_children = filter_tree_by_access(
                node.children, user, user_groups, parent_has_explicit_access=False
            )
            if filtered_children:
                # Has accessible children - include this node but mark it
                filtered_node = FolderTreeNode(
                    id=node.id,
                    code=node.code,
                    name=node.name,
                    name_vi=node.name_vi,
                    icon=node.icon,
                    level=node.level,
                    is_session_folder=node.is_session_folder,
                    file_count=0,  # Don't show file count for inaccessible folders
                    children=filtered_children,
                )
                filtered.append(filtered_node)

    return filtered


@router.get("/folders/tree", response_model=List[FolderTreeNode])
async def get_folder_tree(user=Depends(get_verified_user)):
    """Get complete folder tree for sidebar navigation.

    Filters folders based on user permissions with inheritance:
    - If user has access to parent, all children are accessible
    - If user doesn't have access to parent but has access to child,
      parent is shown (for navigation) but marked as inaccessible
    """
    try:
        tree = AIDocsFolders.get_folder_tree()

        # Filter by access for non-admins
        if user.role != "admin":
            user_groups = get_user_groups(user)
            tree = filter_tree_by_access(tree, user, user_groups)

        return tree
    except Exception as e:
        log.exception(f"Error getting folder tree: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/folders", response_model=FolderListResponse)
async def list_folders(
    parent_id: Optional[str] = Query(None, description="Parent folder ID"),
    user=Depends(get_verified_user),
):
    """List folders, optionally filtered by parent."""
    try:
        folders = AIDocsFolders.get_all_folders(parent_id=parent_id)

        # Filter by access (only for non-admins)
        if user.role != "admin":
            folders = [f for f in folders if f.is_public or check_folder_access(f, user)]

        return FolderListResponse(items=folders, total=len(folders))
    except Exception as e:
        log.exception(f"Error listing folders: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/folders/{folder_id}", response_model=FolderDetailResponse)
async def get_folder(
    folder_id: str,
    request: Request,
    user=Depends(get_verified_user),
):
    """Get folder details with files and subfolders."""
    folder = AIDocsFolders.get_folder_by_id(folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    # Check access
    if not check_folder_access(folder, user):
        raise HTTPException(status_code=403, detail="Access denied")

    # Get files and subfolders
    files = AIDocsFiles.get_files_by_folder(folder_id)
    subfolders = AIDocsFolders.get_all_folders(parent_id=folder_id)

    # Filter files by access for non-admins
    if user.role != "admin":
        files = [f for f in files if f.is_public or check_file_access(f, user)]
        subfolders = [sf for sf in subfolders if sf.is_public or check_folder_access(sf, user)]

    # Log access
    AIDocsAuditLogs.log_event(
        event_type="folder_view",
        resource_type="folder",
        resource_id=folder_id,
        resource_name=folder.name,
        actor_id=user.id,
        actor_name=user.name,
        actor_ip=get_client_ip(request),
    )

    return FolderDetailResponse(
        folder=folder,
        files=files,
        subfolders=subfolders,
    )


@router.get("/folders/code/{folder_code}", response_model=FolderDetailResponse)
async def get_folder_by_code(
    folder_code: str,
    request: Request,
    user=Depends(get_verified_user),
):
    """Get folder by code."""
    folder = AIDocsFolders.get_folder_by_code(folder_code)
    if not folder:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    # Check access
    if not check_folder_access(folder, user):
        raise HTTPException(status_code=403, detail="Access denied")

    # Get files and subfolders
    files = AIDocsFiles.get_files_by_folder(folder.id)
    subfolders = AIDocsFolders.get_all_folders(parent_id=folder.id)

    # Log access
    AIDocsAuditLogs.log_event(
        event_type="folder_view",
        resource_type="folder",
        resource_id=folder.id,
        resource_name=folder.name,
        actor_id=user.id,
        actor_name=user.name,
        actor_ip=get_client_ip(request),
    )

    return FolderDetailResponse(
        folder=folder,
        files=files,
        subfolders=subfolders,
    )


@router.put("/folders/{folder_id}", response_model=FolderModel)
async def update_folder(
    folder_id: str,
    name: Optional[str] = None,
    name_vi: Optional[str] = None,
    description: Optional[str] = None,
    icon: Optional[str] = None,
    is_public: Optional[bool] = None,
    user=Depends(get_admin_user),
):
    """Update folder metadata (admin only)."""
    folder = AIDocsFolders.get_folder_by_id(folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    # Build form with existing values
    from open_webui.models.aidocs import FolderForm
    form = FolderForm(
        code=folder.code,
        name=name if name is not None else folder.name,
        name_vi=name_vi if name_vi is not None else folder.name_vi,
        description=description if description is not None else folder.description,
        icon=icon if icon is not None else folder.icon,
        root_path=folder.root_path,
        parent_id=folder.parent_id,
        level=folder.level,
        sort_order=folder.sort_order,
        is_session_folder=folder.is_session_folder,
        is_public=is_public if is_public is not None else folder.is_public,
    )

    updated = AIDocsFolders.update_folder(folder_id, form)
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to update folder")

    # Audit log
    AIDocsAuditLogs.log_event(
        event_type="folder_update",
        resource_type="folder",
        resource_id=folder_id,
        resource_name=folder.name,
        actor_id=user.id,
        actor_name=user.name,
        details={"changes": {"name": name, "description": description, "icon": icon}},
    )

    return updated


####################
# File Endpoints
####################


@router.get("/files/{file_id}", response_model=FileModel)
async def get_file(
    file_id: str,
    request: Request,
    user=Depends(get_verified_user),
):
    """Get file metadata."""
    file = AIDocsFiles.get_file_by_id(file_id)
    if not file:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    # Check access
    if not check_file_access(file, user):
        raise HTTPException(status_code=403, detail="Access denied")

    return file


@router.get("/files/{file_id}/content")
async def get_file_content(
    file_id: str,
    request: Request,
    user=Depends(get_verified_user),
):
    """Get file content for preview.

    For text-based files (markdown, html, txt), returns content as string.
    For other files, returns appropriate response for preview.
    """
    file = AIDocsFiles.get_file_by_id(file_id)
    if not file:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    # Check access
    if not check_file_access(file, user):
        raise HTTPException(status_code=403, detail="Access denied")

    # Get full file path
    file_path = Path(DOCS_ROOT) / file.file_path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    # Increment view count
    AIDocsFiles.increment_view_count(file_id)

    # Log access
    AIDocsAuditLogs.log_event(
        event_type="file_view",
        resource_type="file",
        resource_id=file_id,
        resource_name=file.filename,
        actor_id=user.id,
        actor_name=user.name,
        actor_ip=get_client_ip(request),
    )

    # Handle based on file type
    extension = file.file_extension or ""

    # Text-based files - return content
    if extension in ("md", "markdown", "txt", "json", "xml", "csv", "html", "htm"):
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            return FileContentResponse(
                content=content,
                mime_type=file.mime_type or "text/plain",
                file=file,
            )
        except Exception as e:
            log.error(f"Error reading file {file_path}: {e}")
            raise HTTPException(status_code=500, detail="Could not read file")

    # Images - return file directly
    if extension in ("png", "jpg", "jpeg", "gif", "svg", "webp"):
        mime_type = file.mime_type or mimetypes.guess_type(str(file_path))[0] or "image/png"
        return FileResponse(
            path=str(file_path),
            media_type=mime_type,
            filename=file.filename,
        )

    # For other files, return file for iframe/object embedding
    mime_type = file.mime_type or mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
    return FileResponse(
        path=str(file_path),
        media_type=mime_type,
        filename=file.filename,
    )


@router.get("/files/{file_id}/download")
async def download_file(
    file_id: str,
    request: Request,
    user=Depends(get_verified_user),
):
    """Download file."""
    file = AIDocsFiles.get_file_by_id(file_id)
    if not file:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    # Check access (download level)
    if not check_file_access(file, user, level="download"):
        raise HTTPException(status_code=403, detail="Access denied")

    # Get full file path
    file_path = Path(DOCS_ROOT) / file.file_path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    # Increment download count
    AIDocsFiles.increment_download_count(file_id)

    # Log access
    AIDocsAuditLogs.log_event(
        event_type="file_download",
        resource_type="file",
        resource_id=file_id,
        resource_name=file.filename,
        actor_id=user.id,
        actor_name=user.name,
        actor_ip=get_client_ip(request),
    )

    mime_type = file.mime_type or mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"

    return FileResponse(
        path=str(file_path),
        media_type=mime_type,
        filename=file.filename,
        headers={"Content-Disposition": f'attachment; filename="{file.filename}"'},
    )


@router.get("/files/{file_id}/view")
async def view_file(
    file_id: str,
    request: Request,
    user=Depends(get_verified_user),
):
    """View file inline (for iframe preview).

    Unlike /content which returns JSON for text files, this returns
    the raw file with appropriate Content-Type for inline viewing.
    """
    file = AIDocsFiles.get_file_by_id(file_id)
    if not file:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    # Check access
    if not check_file_access(file, user):
        raise HTTPException(status_code=403, detail="Access denied")

    # Get full file path
    file_path = Path(DOCS_ROOT) / file.file_path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    # Increment view count
    AIDocsFiles.increment_view_count(file_id)

    mime_type = file.mime_type or mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"

    # Return file inline (not as attachment)
    return FileResponse(
        path=str(file_path),
        media_type=mime_type,
        filename=file.filename,
        headers={"Content-Disposition": f'inline; filename="{file.filename}"'},
    )


@router.get("/files/{file_id}/sibling/{filename:path}")
async def get_sibling_file(
    file_id: str,
    filename: str,
    request: Request,
    user=Depends(get_verified_user),
):
    """Get a sibling file from the same directory.

    This allows HTML files to load relative CSS/JS/images.
    Example: If file is /docs/report/index.html,
    /sibling/style.css returns /docs/report/style.css
    """
    file = AIDocsFiles.get_file_by_id(file_id)
    if not file:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    # Check access to parent file
    if not check_file_access(file, user):
        raise HTTPException(status_code=403, detail="Access denied")

    # Get parent directory of the original file
    file_path = Path(DOCS_ROOT) / file.file_path
    parent_dir = file_path.parent

    # Resolve sibling file path (prevent path traversal)
    sibling_path = (parent_dir / filename).resolve()

    # Security check: ensure sibling is within DOCS_ROOT
    docs_root_resolved = Path(DOCS_ROOT).resolve()
    if not str(sibling_path).startswith(str(docs_root_resolved)):
        raise HTTPException(status_code=403, detail="Access denied - path traversal detected")

    if not sibling_path.exists():
        raise HTTPException(status_code=404, detail=f"Sibling file not found: {filename}")

    if not sibling_path.is_file():
        raise HTTPException(status_code=400, detail="Not a file")

    mime_type = mimetypes.guess_type(str(sibling_path))[0] or "application/octet-stream"

    return FileResponse(
        path=str(sibling_path),
        media_type=mime_type,
        headers={"Content-Disposition": f'inline; filename="{sibling_path.name}"'},
    )


@router.put("/files/{file_id}", response_model=FileModel)
async def update_file(
    file_id: str,
    form_data: FileForm,
    user=Depends(get_admin_user),
):
    """Update file metadata (admin only)."""
    file = AIDocsFiles.get_file_by_id(file_id)
    if not file:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    updated = AIDocsFiles.update_file(file_id, form_data)
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to update file")

    # Audit log
    AIDocsAuditLogs.log_event(
        event_type="file_update",
        resource_type="file",
        resource_id=file_id,
        resource_name=file.filename,
        actor_id=user.id,
        actor_name=user.name,
        details=form_data.model_dump(exclude_unset=True),
    )

    return updated


####################
# Search Endpoints
####################


@router.get("/search", response_model=SearchResponse)
async def search_documents(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(50, ge=1, le=200),
    user=Depends(get_verified_user),
):
    """Search documents by filename, title, or path."""
    try:
        files = AIDocsFiles.search_files(q, limit=limit)

        # Filter by access for non-admins
        if user.role != "admin":
            files = [f for f in files if f.is_public or check_file_access(f, user)]

        # Convert to search results
        results = []
        for f in files:
            folder = AIDocsFolders.get_folder_by_id(f.folder_id)
            results.append(SearchResult(
                id=f.id,
                type="file",
                name=f.title or f.filename,
                path=f.file_path,
                icon=f.icon,
                file_type=f.file_type,
                rank=1.0,
            ))

        return SearchResponse(items=results, total=len(results), query=q)
    except Exception as e:
        log.exception(f"Error searching documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


####################
# Access Control Endpoints
####################


@router.get("/access/check")
async def check_access(
    resource_type: str = Query(..., description="folder or file"),
    resource_id: str = Query(..., description="Resource ID"),
    user=Depends(get_verified_user),
):
    """Check user's access to a resource."""
    user_groups = get_user_groups(user)
    has_access = AIDocsAccessControl.check_access(
        resource_type=resource_type,
        resource_id=resource_id,
        user_id=user.id,
        user_groups=user_groups,
    )
    return {"has_access": has_access, "user_id": user.id}


@router.get("/folders/{folder_id}/access", response_model=List[AccessModel])
async def get_folder_access(
    folder_id: str,
    user=Depends(get_admin_user),
):
    """Get access rules for a folder (admin only)."""
    folder = AIDocsFolders.get_folder_by_id(folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    return AIDocsAccessControl.get_access_for_resource("folder", folder_id)


@router.put("/folders/{folder_id}/access", response_model=AccessModel)
async def set_folder_access(
    folder_id: str,
    target_type: str = Query(..., description="group or user"),
    target_id: str = Query(..., description="Group or user ID"),
    access_level: str = Query("view", description="view, download, or manage"),
    user=Depends(get_admin_user),
):
    """Set access rule for a folder (admin only)."""
    folder = AIDocsFolders.get_folder_by_id(folder_id)
    if not folder:
        raise HTTPException(status_code=404, detail=ERROR_MESSAGES.NOT_FOUND)

    form = AccessForm(
        resource_type="folder",
        resource_id=folder_id,
        target_type=target_type,
        target_id=target_id,
        access_level=access_level,
    )

    access = AIDocsAccessControl.create_access(form, user.id)
    if not access:
        raise HTTPException(status_code=500, detail="Failed to create access rule")

    # Audit log
    AIDocsAuditLogs.log_event(
        event_type="access_granted",
        resource_type="folder",
        resource_id=folder_id,
        resource_name=folder.name,
        actor_id=user.id,
        actor_name=user.name,
        details={
            "target_type": target_type,
            "target_id": target_id,
            "access_level": access_level,
        },
    )

    return access


@router.delete("/access/{access_id}")
async def delete_access(
    access_id: str,
    user=Depends(get_admin_user),
):
    """Delete an access rule (admin only)."""
    success = AIDocsAccessControl.delete_access(access_id)
    if not success:
        raise HTTPException(status_code=404, detail="Access rule not found")

    # Audit log
    AIDocsAuditLogs.log_event(
        event_type="access_revoked",
        actor_id=user.id,
        actor_name=user.name,
        details={"access_id": access_id},
    )

    return {"status": "ok"}


####################
# Audit Log Endpoints
####################


@router.get("/audit", response_model=AuditLogListResponse)
async def list_audit_logs(
    event_type: Optional[str] = Query(None),
    resource_type: Optional[str] = Query(None),
    actor_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(PAGE_SIZE, ge=1, le=100),
    user=Depends(get_admin_user),
):
    """List audit logs (admin only)."""
    try:
        offset = (page - 1) * page_size
        logs, total = AIDocsAuditLogs.get_audit_logs(
            limit=page_size,
            offset=offset,
            event_type=event_type,
            resource_type=resource_type,
            actor_id=actor_id,
        )

        return AuditLogListResponse(
            items=logs,
            total=total,
            page=page,
            page_size=page_size,
        )
    except Exception as e:
        log.exception(f"Error listing audit logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))
