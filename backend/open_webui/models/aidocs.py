"""
AI-Docs Document Management Models for Open WebUI.

This module implements a document management system for browsing and viewing
documentation files from the n9/docs directory. Features include:
- Hierarchical folder structure with metadata
- File previews with multiple formats (MD, HTML, DOCX, PDF, Excel, etc.)
- Permission-based access control (group/user)
- Audit logging for document access

Database Schema:
- aidocs_folder: Document folders/categories with hierarchy
- aidocs_file: Individual files with metadata and preview methods
- aidocs_access: Permission assignments (group/user → folder/file)
- aidocs_audit_log: Access audit trail

Author: Open WebUI Team
Created: 2026-02-04
"""

import logging
import hashlib
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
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
    Index,
)
from sqlalchemy.orm import relationship

from open_webui.internal.db import Base, JSONField, get_db
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])


####################
# Enums
####################


class FileType(str, Enum):
    """File types for documents."""
    MARKDOWN = "md"
    HTML = "html"
    DOCX = "docx"
    PDF = "pdf"
    XLSX = "xlsx"
    IMAGE = "image"
    CAD = "cad"
    VIDEO = "video"
    OTHER = "other"


class PreviewMethod(str, Enum):
    """Preview methods for different file types."""
    MARKDOWN_RENDER = "markdown_render"
    HTML_IFRAME = "html_iframe"
    OFFICE_PREVIEW = "office_preview"
    UNIVER_SHEET = "univer_sheet"
    CAD_VIEWER = "cad_viewer"
    IMAGE_PREVIEW = "image_preview"
    VIDEO_PLAYER = "video_player"
    DOWNLOAD_ONLY = "download_only"


class AccessLevel(str, Enum):
    """Access levels for documents."""
    VIEW = "view"
    DOWNLOAD = "download"
    MANAGE = "manage"


class TargetType(str, Enum):
    """Target type for access assignments."""
    GROUP = "group"
    USER = "user"


class ResourceType(str, Enum):
    """Resource types for access control."""
    FOLDER = "folder"
    FILE = "file"


####################
# SQLAlchemy Models
####################


class AIDocsFolder(Base):
    """Document folder for hierarchical organization."""
    __tablename__ = "aidocs_folder"

    id = Column(String(100), primary_key=True)
    code = Column(String(100), nullable=False, unique=True)
    name = Column(String(300), nullable=False)
    name_vi = Column(String(300), nullable=True)
    description = Column(Text, nullable=True)
    description_vi = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True, default="📁")
    root_path = Column(String(500), nullable=False)  # Relative path from docs/
    parent_id = Column(String(100), ForeignKey("aidocs_folder.id"), nullable=True)
    level = Column(Integer, nullable=False, default=1)
    sort_order = Column(Integer, nullable=False, default=0)
    is_session_folder = Column(Boolean, nullable=False, default=False)
    is_public = Column(Boolean, nullable=False, default=True)
    file_count = Column(Integer, nullable=False, default=0)
    total_size = Column(BigInteger, nullable=False, default=0)
    meta = Column(JSONField, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)
    synced_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_aidocs_folder_parent", "parent_id"),
        Index("idx_aidocs_folder_code", "code"),
        Index("idx_aidocs_folder_root_path", "root_path"),
    )


class AIDocsFile(Base):
    """Individual file with metadata and preview settings."""
    __tablename__ = "aidocs_file"

    id = Column(String(100), primary_key=True)
    folder_id = Column(String(100), ForeignKey("aidocs_folder.id"), nullable=False)
    filename = Column(String(300), nullable=False)
    title = Column(String(300), nullable=True)
    title_vi = Column(String(300), nullable=True)
    description = Column(Text, nullable=True)
    file_path = Column(String(1000), nullable=False)  # Full relative path
    file_type = Column(String(20), nullable=False, default="other")
    file_extension = Column(String(20), nullable=True)
    mime_type = Column(String(100), nullable=True)
    preview_method = Column(String(50), nullable=False, default="download_only")
    file_size = Column(BigInteger, nullable=False, default=0)
    content_hash = Column(String(64), nullable=True)  # SHA256
    icon = Column(String(50), nullable=True)
    sort_order = Column(Integer, nullable=False, default=0)
    is_public = Column(Boolean, nullable=False, default=True)
    view_count = Column(Integer, nullable=False, default=0)
    download_count = Column(Integer, nullable=False, default=0)
    meta = Column(JSONField, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)
    synced_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_aidocs_file_folder", "folder_id"),
        Index("idx_aidocs_file_type", "file_type"),
        Index("idx_aidocs_file_path", "file_path"),
        Index("idx_aidocs_file_hash", "content_hash"),
    )


class AIDocsAccess(Base):
    """Permission assignments for folders/files."""
    __tablename__ = "aidocs_access"

    id = Column(String(100), primary_key=True, default=lambda: str(uuid4()))
    resource_type = Column(String(20), nullable=False)  # folder, file
    resource_id = Column(String(100), nullable=False)
    target_type = Column(String(10), nullable=False)  # group, user
    target_id = Column(String(255), nullable=False)
    access_level = Column(String(20), nullable=False, default="view")
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=True)

    __table_args__ = (
        Index("idx_aidocs_access_resource", "resource_type", "resource_id"),
        Index("idx_aidocs_access_target", "target_type", "target_id"),
    )


class AIDocsAuditLog(Base):
    """Audit log for document access."""
    __tablename__ = "aidocs_audit_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    event_type = Column(String(50), nullable=False)  # view, download, search, sync
    resource_type = Column(String(20), nullable=True)
    resource_id = Column(String(100), nullable=True)
    resource_name = Column(String(300), nullable=True)
    actor_id = Column(String(255), nullable=True)
    actor_name = Column(String(200), nullable=True)
    actor_ip = Column(String(50), nullable=True)
    details = Column(JSONField, nullable=True)
    was_successful = Column(Boolean, nullable=False, default=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_aidocs_audit_event", "event_type"),
        Index("idx_aidocs_audit_resource", "resource_type", "resource_id"),
        Index("idx_aidocs_audit_actor", "actor_id"),
        Index("idx_aidocs_audit_created", "created_at"),
    )


####################
# Pydantic Models
####################


class FolderModel(BaseModel):
    """Pydantic model for Folder."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    description_vi: Optional[str] = None
    icon: Optional[str] = "📁"
    root_path: str
    parent_id: Optional[str] = None
    level: int = 1
    sort_order: int = 0
    is_session_folder: bool = False
    is_public: bool = True
    file_count: int = 0
    total_size: int = 0
    meta: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    synced_at: Optional[datetime] = None


class FolderWithChildren(FolderModel):
    """Folder with children for tree structure."""
    children: List["FolderWithChildren"] = []
    files: List["FileModel"] = []


class FolderForm(BaseModel):
    """Form for creating/updating folders."""
    code: str
    name: str
    name_vi: Optional[str] = None
    description: Optional[str] = None
    description_vi: Optional[str] = None
    icon: Optional[str] = "📁"
    root_path: str
    parent_id: Optional[str] = None
    level: int = 1
    sort_order: int = 0
    is_session_folder: bool = False
    is_public: bool = True


class FileModel(BaseModel):
    """Pydantic model for File."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    folder_id: str
    filename: str
    title: Optional[str] = None
    title_vi: Optional[str] = None
    description: Optional[str] = None
    file_path: str
    file_type: str = "other"
    file_extension: Optional[str] = None
    mime_type: Optional[str] = None
    preview_method: str = "download_only"
    file_size: int = 0
    content_hash: Optional[str] = None
    icon: Optional[str] = None
    sort_order: int = 0
    is_public: bool = True
    view_count: int = 0
    download_count: int = 0
    meta: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    synced_at: Optional[datetime] = None


class FileForm(BaseModel):
    """Form for updating file metadata."""
    title: Optional[str] = None
    title_vi: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    sort_order: Optional[int] = None
    is_public: Optional[bool] = None


class AccessModel(BaseModel):
    """Pydantic model for Access."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    resource_type: str
    resource_id: str
    target_type: str
    target_id: str
    access_level: str = "view"
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    created_at: Optional[datetime] = None
    created_by: Optional[str] = None


class AccessForm(BaseModel):
    """Form for creating access rules."""
    resource_type: str  # folder, file
    resource_id: str
    target_type: str  # group, user
    target_id: str
    access_level: str = "view"
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None


class AuditLogModel(BaseModel):
    """Pydantic model for Audit Log."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    resource_name: Optional[str] = None
    actor_id: Optional[str] = None
    actor_name: Optional[str] = None
    actor_ip: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    was_successful: bool = True
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None


class SyncResult(BaseModel):
    """Result of sync operation."""
    folders_created: int = 0
    folders_updated: int = 0
    files_created: int = 0
    files_updated: int = 0
    files_deleted: int = 0
    total_files: int = 0
    total_size: int = 0
    errors: List[str] = []
    duration_ms: int = 0


class FolderTreeNode(BaseModel):
    """Node in folder tree for sidebar."""
    id: str
    code: str
    name: str
    name_vi: Optional[str] = None
    icon: Optional[str] = "📁"
    level: int = 1
    is_session_folder: bool = False
    file_count: int = 0
    children: List["FolderTreeNode"] = []


class SearchResult(BaseModel):
    """Search result item."""
    id: str
    type: str  # folder, file
    name: str
    path: str
    snippet: Optional[str] = None
    icon: Optional[str] = None
    file_type: Optional[str] = None
    rank: float = 0.0


####################
# Repository Classes
####################


class FoldersTable:
    """Repository for AI-Docs Folders."""

    def insert_folder(self, form_data: FolderForm, folder_id: Optional[str] = None) -> Optional[FolderModel]:
        """Insert a new folder."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)
                folder = AIDocsFolder(
                    id=folder_id or str(uuid4()),
                    code=form_data.code,
                    name=form_data.name,
                    name_vi=form_data.name_vi,
                    description=form_data.description,
                    description_vi=form_data.description_vi,
                    icon=form_data.icon,
                    root_path=form_data.root_path,
                    parent_id=form_data.parent_id,
                    level=form_data.level,
                    sort_order=form_data.sort_order,
                    is_session_folder=form_data.is_session_folder,
                    is_public=form_data.is_public,
                    created_at=now,
                    updated_at=now,
                    synced_at=now,
                )
                db.add(folder)
                db.commit()
                db.refresh(folder)
                return FolderModel.model_validate(folder)
            except Exception as e:
                log.exception(f"Error inserting folder: {e}")
                db.rollback()
                return None

    def get_folder_by_id(self, folder_id: str) -> Optional[FolderModel]:
        """Get folder by ID."""
        with get_db() as db:
            try:
                folder = db.query(AIDocsFolder).filter(AIDocsFolder.id == folder_id).first()
                return FolderModel.model_validate(folder) if folder else None
            except Exception as e:
                log.exception(f"Error getting folder {folder_id}: {e}")
                return None

    def get_folder_by_code(self, code: str) -> Optional[FolderModel]:
        """Get folder by code."""
        with get_db() as db:
            try:
                folder = db.query(AIDocsFolder).filter(AIDocsFolder.code == code).first()
                return FolderModel.model_validate(folder) if folder else None
            except Exception as e:
                log.exception(f"Error getting folder by code {code}: {e}")
                return None

    def get_folder_by_path(self, root_path: str) -> Optional[FolderModel]:
        """Get folder by root path."""
        with get_db() as db:
            try:
                folder = db.query(AIDocsFolder).filter(AIDocsFolder.root_path == root_path).first()
                return FolderModel.model_validate(folder) if folder else None
            except Exception as e:
                log.exception(f"Error getting folder by path {root_path}: {e}")
                return None

    def get_all_folders(self, parent_id: Optional[str] = None) -> List[FolderModel]:
        """Get all folders, optionally filtered by parent."""
        with get_db() as db:
            try:
                query = db.query(AIDocsFolder)
                if parent_id is not None:
                    query = query.filter(AIDocsFolder.parent_id == parent_id)
                else:
                    query = query.filter(AIDocsFolder.parent_id == None)
                folders = query.order_by(AIDocsFolder.sort_order, AIDocsFolder.name).all()
                return [FolderModel.model_validate(f) for f in folders]
            except Exception as e:
                log.exception(f"Error getting folders: {e}")
                return []

    def get_folder_tree(self) -> List[FolderTreeNode]:
        """Get complete folder tree."""
        with get_db() as db:
            try:
                folders = db.query(AIDocsFolder).order_by(
                    AIDocsFolder.level, AIDocsFolder.sort_order, AIDocsFolder.name
                ).all()

                # Build tree structure
                folder_map: Dict[str, FolderTreeNode] = {}
                root_nodes: List[FolderTreeNode] = []

                for f in folders:
                    node = FolderTreeNode(
                        id=f.id,
                        code=f.code,
                        name=f.name,
                        name_vi=f.name_vi,
                        icon=f.icon,
                        level=f.level,
                        is_session_folder=f.is_session_folder,
                        file_count=f.file_count,
                        children=[],
                    )
                    folder_map[f.id] = node

                    if f.parent_id and f.parent_id in folder_map:
                        folder_map[f.parent_id].children.append(node)
                    elif not f.parent_id:
                        root_nodes.append(node)

                return root_nodes
            except Exception as e:
                log.exception(f"Error getting folder tree: {e}")
                return []

    def update_folder(self, folder_id: str, form_data: FolderForm) -> Optional[FolderModel]:
        """Update folder."""
        with get_db() as db:
            try:
                folder = db.query(AIDocsFolder).filter(AIDocsFolder.id == folder_id).first()
                if not folder:
                    return None
                for key, value in form_data.model_dump(exclude_unset=True).items():
                    setattr(folder, key, value)
                folder.updated_at = datetime.now(timezone.utc)
                db.commit()
                db.refresh(folder)
                return FolderModel.model_validate(folder)
            except Exception as e:
                log.exception(f"Error updating folder {folder_id}: {e}")
                db.rollback()
                return None

    def update_folder_stats(self, folder_id: str, file_count: int, total_size: int) -> bool:
        """Update folder statistics."""
        with get_db() as db:
            try:
                folder = db.query(AIDocsFolder).filter(AIDocsFolder.id == folder_id).first()
                if folder:
                    folder.file_count = file_count
                    folder.total_size = total_size
                    folder.synced_at = datetime.now(timezone.utc)
                    db.commit()
                    return True
                return False
            except Exception as e:
                log.exception(f"Error updating folder stats {folder_id}: {e}")
                return False

    def delete_folder(self, folder_id: str) -> bool:
        """Delete folder by ID."""
        with get_db() as db:
            try:
                result = db.query(AIDocsFolder).filter(AIDocsFolder.id == folder_id).delete()
                db.commit()
                return result > 0
            except Exception as e:
                log.exception(f"Error deleting folder {folder_id}: {e}")
                db.rollback()
                return False


class FilesTable:
    """Repository for AI-Docs Files."""

    def insert_file(
        self,
        folder_id: str,
        filename: str,
        file_path: str,
        file_type: str,
        preview_method: str,
        file_size: int = 0,
        content_hash: Optional[str] = None,
        file_id: Optional[str] = None,
    ) -> Optional[FileModel]:
        """Insert a new file."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)

                # Determine file extension and mime type
                path = Path(filename)
                extension = path.suffix.lower().lstrip(".")
                mime_type = self._get_mime_type(extension)
                icon = self._get_file_icon(file_type, extension)

                file = AIDocsFile(
                    id=file_id or str(uuid4()),
                    folder_id=folder_id,
                    filename=filename,
                    title=path.stem,
                    file_path=file_path,
                    file_type=file_type,
                    file_extension=extension,
                    mime_type=mime_type,
                    preview_method=preview_method,
                    file_size=file_size,
                    content_hash=content_hash,
                    icon=icon,
                    created_at=now,
                    updated_at=now,
                    synced_at=now,
                )
                db.add(file)
                db.commit()
                db.refresh(file)
                return FileModel.model_validate(file)
            except Exception as e:
                log.exception(f"Error inserting file: {e}")
                db.rollback()
                return None

    def get_file_by_id(self, file_id: str) -> Optional[FileModel]:
        """Get file by ID."""
        with get_db() as db:
            try:
                file = db.query(AIDocsFile).filter(AIDocsFile.id == file_id).first()
                return FileModel.model_validate(file) if file else None
            except Exception as e:
                log.exception(f"Error getting file {file_id}: {e}")
                return None

    def get_file_by_path(self, file_path: str) -> Optional[FileModel]:
        """Get file by path."""
        with get_db() as db:
            try:
                file = db.query(AIDocsFile).filter(AIDocsFile.file_path == file_path).first()
                return FileModel.model_validate(file) if file else None
            except Exception as e:
                log.exception(f"Error getting file by path {file_path}: {e}")
                return None

    def get_files_by_folder(self, folder_id: str) -> List[FileModel]:
        """Get all files in a folder."""
        with get_db() as db:
            try:
                files = (
                    db.query(AIDocsFile)
                    .filter(AIDocsFile.folder_id == folder_id)
                    .order_by(AIDocsFile.sort_order, AIDocsFile.filename)
                    .all()
                )
                return [FileModel.model_validate(f) for f in files]
            except Exception as e:
                log.exception(f"Error getting files for folder {folder_id}: {e}")
                return []

    def update_file(self, file_id: str, form_data: FileForm) -> Optional[FileModel]:
        """Update file metadata."""
        with get_db() as db:
            try:
                file = db.query(AIDocsFile).filter(AIDocsFile.id == file_id).first()
                if not file:
                    return None
                for key, value in form_data.model_dump(exclude_unset=True).items():
                    if value is not None:
                        setattr(file, key, value)
                file.updated_at = datetime.now(timezone.utc)
                db.commit()
                db.refresh(file)
                return FileModel.model_validate(file)
            except Exception as e:
                log.exception(f"Error updating file {file_id}: {e}")
                db.rollback()
                return None

    def update_file_hash(self, file_id: str, content_hash: str, file_size: int) -> bool:
        """Update file hash and size."""
        with get_db() as db:
            try:
                file = db.query(AIDocsFile).filter(AIDocsFile.id == file_id).first()
                if file:
                    file.content_hash = content_hash
                    file.file_size = file_size
                    file.synced_at = datetime.now(timezone.utc)
                    db.commit()
                    return True
                return False
            except Exception as e:
                log.exception(f"Error updating file hash {file_id}: {e}")
                return False

    def increment_view_count(self, file_id: str) -> bool:
        """Increment view count."""
        with get_db() as db:
            try:
                file = db.query(AIDocsFile).filter(AIDocsFile.id == file_id).first()
                if file:
                    file.view_count = (file.view_count or 0) + 1
                    db.commit()
                    return True
                return False
            except Exception as e:
                log.exception(f"Error incrementing view count {file_id}: {e}")
                return False

    def increment_download_count(self, file_id: str) -> bool:
        """Increment download count."""
        with get_db() as db:
            try:
                file = db.query(AIDocsFile).filter(AIDocsFile.id == file_id).first()
                if file:
                    file.download_count = (file.download_count or 0) + 1
                    db.commit()
                    return True
                return False
            except Exception as e:
                log.exception(f"Error incrementing download count {file_id}: {e}")
                return False

    def delete_file(self, file_id: str) -> bool:
        """Delete file by ID."""
        with get_db() as db:
            try:
                result = db.query(AIDocsFile).filter(AIDocsFile.id == file_id).delete()
                db.commit()
                return result > 0
            except Exception as e:
                log.exception(f"Error deleting file {file_id}: {e}")
                db.rollback()
                return False

    def delete_files_by_folder(self, folder_id: str) -> int:
        """Delete all files in a folder."""
        with get_db() as db:
            try:
                count = db.query(AIDocsFile).filter(AIDocsFile.folder_id == folder_id).delete()
                db.commit()
                return count
            except Exception as e:
                log.exception(f"Error deleting files for folder {folder_id}: {e}")
                db.rollback()
                return 0

    def search_files(self, query: str, limit: int = 50) -> List[FileModel]:
        """Search files by filename or title."""
        with get_db() as db:
            try:
                search_pattern = f"%{query}%"
                files = (
                    db.query(AIDocsFile)
                    .filter(
                        (AIDocsFile.filename.ilike(search_pattern)) |
                        (AIDocsFile.title.ilike(search_pattern))
                    )
                    .order_by(AIDocsFile.filename)
                    .limit(limit)
                    .all()
                )
                return [FileModel.model_validate(f) for f in files]
            except Exception as e:
                log.exception(f"Error searching files: {e}")
                return []

    def _get_mime_type(self, extension: str) -> str:
        """Get MIME type for file extension."""
        mime_map = {
            "md": "text/markdown",
            "html": "text/html",
            "htm": "text/html",
            "pdf": "application/pdf",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "doc": "application/msword",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "xls": "application/vnd.ms-excel",
            "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "png": "image/png",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "gif": "image/gif",
            "svg": "image/svg+xml",
            "mp4": "video/mp4",
            "webm": "video/webm",
            "json": "application/json",
            "xml": "application/xml",
            "txt": "text/plain",
            "csv": "text/csv",
        }
        return mime_map.get(extension, "application/octet-stream")

    def _get_file_icon(self, file_type: str, extension: str) -> str:
        """Get icon for file type."""
        icon_map = {
            "md": "📝",
            "html": "🌐",
            "pdf": "📕",
            "docx": "📘",
            "doc": "📘",
            "xlsx": "📗",
            "xls": "📗",
            "pptx": "📙",
            "png": "🖼️",
            "jpg": "🖼️",
            "jpeg": "🖼️",
            "gif": "🖼️",
            "svg": "🎨",
            "mp4": "🎬",
            "webm": "🎬",
            "json": "📋",
            "xml": "📋",
            "txt": "📄",
            "csv": "📊",
        }
        return icon_map.get(extension, "📄")


class AccessTable:
    """Repository for AI-Docs Access Control."""

    def create_access(self, form_data: AccessForm, user_id: str) -> Optional[AccessModel]:
        """Create access rule."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)
                access = AIDocsAccess(
                    id=str(uuid4()),
                    resource_type=form_data.resource_type,
                    resource_id=form_data.resource_id,
                    target_type=form_data.target_type,
                    target_id=form_data.target_id,
                    access_level=form_data.access_level,
                    valid_from=form_data.valid_from or now,
                    valid_until=form_data.valid_until,
                    created_at=now,
                    created_by=user_id,
                )
                db.add(access)
                db.commit()
                db.refresh(access)
                return AccessModel.model_validate(access)
            except Exception as e:
                log.exception(f"Error creating access: {e}")
                db.rollback()
                return None

    def get_access_for_resource(
        self, resource_type: str, resource_id: str
    ) -> List[AccessModel]:
        """Get all access rules for a resource."""
        with get_db() as db:
            try:
                rules = (
                    db.query(AIDocsAccess)
                    .filter(
                        AIDocsAccess.resource_type == resource_type,
                        AIDocsAccess.resource_id == resource_id,
                    )
                    .all()
                )
                return [AccessModel.model_validate(r) for r in rules]
            except Exception as e:
                log.exception(f"Error getting access rules: {e}")
                return []

    def check_access(
        self,
        resource_type: str,
        resource_id: str,
        user_id: str,
        user_groups: List[str],
        required_level: str = "view",
    ) -> bool:
        """Check if user has access to resource."""
        with get_db() as db:
            try:
                now = datetime.now(timezone.utc)

                # Check user-specific access
                user_access = (
                    db.query(AIDocsAccess)
                    .filter(
                        AIDocsAccess.resource_type == resource_type,
                        AIDocsAccess.resource_id == resource_id,
                        AIDocsAccess.target_type == "user",
                        AIDocsAccess.target_id == user_id,
                        AIDocsAccess.valid_from <= now,
                        (AIDocsAccess.valid_until == None) | (AIDocsAccess.valid_until >= now),
                    )
                    .first()
                )

                if user_access:
                    return self._check_level(user_access.access_level, required_level)

                # Check group access
                if user_groups:
                    group_access = (
                        db.query(AIDocsAccess)
                        .filter(
                            AIDocsAccess.resource_type == resource_type,
                            AIDocsAccess.resource_id == resource_id,
                            AIDocsAccess.target_type == "group",
                            AIDocsAccess.target_id.in_(user_groups),
                            AIDocsAccess.valid_from <= now,
                            (AIDocsAccess.valid_until == None) | (AIDocsAccess.valid_until >= now),
                        )
                        .first()
                    )
                    if group_access:
                        return self._check_level(group_access.access_level, required_level)

                return False
            except Exception as e:
                log.exception(f"Error checking access: {e}")
                return False

    def delete_access(self, access_id: str) -> bool:
        """Delete access rule."""
        with get_db() as db:
            try:
                result = db.query(AIDocsAccess).filter(AIDocsAccess.id == access_id).delete()
                db.commit()
                return result > 0
            except Exception as e:
                log.exception(f"Error deleting access {access_id}: {e}")
                db.rollback()
                return False

    def _check_level(self, granted: str, required: str) -> bool:
        """Check if granted level meets required level."""
        levels = {"view": 1, "download": 2, "manage": 3}
        return levels.get(granted, 0) >= levels.get(required, 0)


class AuditLogTable:
    """Repository for AI-Docs Audit Logs."""

    def log_event(
        self,
        event_type: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        resource_name: Optional[str] = None,
        actor_id: Optional[str] = None,
        actor_name: Optional[str] = None,
        actor_ip: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        was_successful: bool = True,
        error_message: Optional[str] = None,
    ) -> Optional[AuditLogModel]:
        """Create audit log entry."""
        with get_db() as db:
            try:
                audit = AIDocsAuditLog(
                    event_type=event_type,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    resource_name=resource_name,
                    actor_id=actor_id,
                    actor_name=actor_name,
                    actor_ip=actor_ip,
                    details=details,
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
        event_type: Optional[str] = None,
        resource_type: Optional[str] = None,
        actor_id: Optional[str] = None,
    ) -> tuple[List[AuditLogModel], int]:
        """Get audit logs with filters."""
        with get_db() as db:
            try:
                query = db.query(AIDocsAuditLog)
                if event_type:
                    query = query.filter(AIDocsAuditLog.event_type == event_type)
                if resource_type:
                    query = query.filter(AIDocsAuditLog.resource_type == resource_type)
                if actor_id:
                    query = query.filter(AIDocsAuditLog.actor_id == actor_id)

                total = query.count()
                logs = (
                    query.order_by(AIDocsAuditLog.created_at.desc())
                    .limit(limit)
                    .offset(offset)
                    .all()
                )
                return [AuditLogModel.model_validate(l) for l in logs], total
            except Exception as e:
                log.exception(f"Error getting audit logs: {e}")
                return [], 0


####################
# Singleton Instances
####################

AIDocsFolders = FoldersTable()
AIDocsFiles = FilesTable()
AIDocsAccessControl = AccessTable()
AIDocsAuditLogs = AuditLogTable()


# Enable forward references for recursive model
FolderWithChildren.model_rebuild()
FolderTreeNode.model_rebuild()
