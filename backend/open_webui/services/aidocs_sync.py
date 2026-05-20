"""
AI-Docs Sync Service for Open WebUI.

This service scans the n9/docs directory and syncs metadata to the database.
Features:
- Recursive directory scanning
- Session folder special handling (extracts title from README.md)
- File type detection and preview method assignment
- Content hash calculation for change detection
- Hierarchical folder structure preservation

Author: Open WebUI Team
Created: 2026-02-04
"""

import hashlib
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Tuple, Any

from open_webui.models.aidocs import (
    AIDocsFolders,
    AIDocsFiles,
    AIDocsAuditLogs,
    FolderForm,
    FileModel,
    FolderModel,
    SyncResult,
    FileType,
    PreviewMethod,
)
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])


# File type mappings
FILE_TYPE_MAP = {
    # Markdown
    "md": (FileType.MARKDOWN, PreviewMethod.MARKDOWN_RENDER),
    "markdown": (FileType.MARKDOWN, PreviewMethod.MARKDOWN_RENDER),
    # HTML
    "html": (FileType.HTML, PreviewMethod.HTML_IFRAME),
    "htm": (FileType.HTML, PreviewMethod.HTML_IFRAME),
    # Documents
    "docx": (FileType.DOCX, PreviewMethod.OFFICE_PREVIEW),
    "doc": (FileType.DOCX, PreviewMethod.OFFICE_PREVIEW),
    "pdf": (FileType.PDF, PreviewMethod.OFFICE_PREVIEW),
    # Spreadsheets
    "xlsx": (FileType.XLSX, PreviewMethod.UNIVER_SHEET),
    "xls": (FileType.XLSX, PreviewMethod.UNIVER_SHEET),
    "csv": (FileType.XLSX, PreviewMethod.UNIVER_SHEET),
    # Images
    "png": (FileType.IMAGE, PreviewMethod.IMAGE_PREVIEW),
    "jpg": (FileType.IMAGE, PreviewMethod.IMAGE_PREVIEW),
    "jpeg": (FileType.IMAGE, PreviewMethod.IMAGE_PREVIEW),
    "gif": (FileType.IMAGE, PreviewMethod.IMAGE_PREVIEW),
    "svg": (FileType.IMAGE, PreviewMethod.IMAGE_PREVIEW),
    "webp": (FileType.IMAGE, PreviewMethod.IMAGE_PREVIEW),
    # Video
    "mp4": (FileType.VIDEO, PreviewMethod.VIDEO_PLAYER),
    "webm": (FileType.VIDEO, PreviewMethod.VIDEO_PLAYER),
    "mov": (FileType.VIDEO, PreviewMethod.VIDEO_PLAYER),
    # CAD (future support)
    "dwg": (FileType.CAD, PreviewMethod.CAD_VIEWER),
    "dxf": (FileType.CAD, PreviewMethod.CAD_VIEWER),
}

# Folders to skip during sync
SKIP_FOLDERS = {
    "__pycache__",
    ".git",
    ".svn",
    "node_modules",
    ".DS_Store",
    "tmp_backup",
}

# Files to skip
SKIP_FILES = {
    ".gitkeep",
    ".DS_Store",
    "Thumbs.db",
}


class AIDocsSyncService:
    """Service for syncing docs folder to database."""

    def __init__(self, docs_root: str = "/u01/apps/n9/docs"):
        """Initialize sync service.

        Args:
            docs_root: Root path for documentation files
        """
        self.docs_root = Path(docs_root)
        self.result = SyncResult()
        self.folder_cache: Dict[str, str] = {}  # path -> folder_id

    def sync(self, user_id: Optional[str] = None, user_name: Optional[str] = None) -> SyncResult:
        """Run full sync of docs directory.

        Args:
            user_id: ID of user triggering sync (for audit)
            user_name: Name of user triggering sync (for audit)

        Returns:
            SyncResult with statistics
        """
        start_time = time.time()
        self.result = SyncResult()
        self.folder_cache = {}

        try:
            if not self.docs_root.exists():
                self.result.errors.append(f"Docs root not found: {self.docs_root}")
                return self.result

            log.info(f"Starting AI-Docs sync from {self.docs_root}")

            # Sync folders recursively
            self._sync_folder(self.docs_root, parent_id=None, level=1)

            # Update folder statistics
            self._update_folder_stats()

            # Log sync event
            AIDocsAuditLogs.log_event(
                event_type="sync",
                actor_id=user_id,
                actor_name=user_name,
                details={
                    "folders_created": self.result.folders_created,
                    "folders_updated": self.result.folders_updated,
                    "files_created": self.result.files_created,
                    "files_updated": self.result.files_updated,
                    "total_files": self.result.total_files,
                    "total_size": self.result.total_size,
                },
                was_successful=len(self.result.errors) == 0,
                error_message="; ".join(self.result.errors) if self.result.errors else None,
            )

            self.result.duration_ms = int((time.time() - start_time) * 1000)
            log.info(
                f"AI-Docs sync completed: {self.result.folders_created} folders, "
                f"{self.result.files_created} files in {self.result.duration_ms}ms"
            )

        except Exception as e:
            log.exception(f"Error during sync: {e}")
            self.result.errors.append(str(e))

        return self.result

    def _sync_folder(
        self,
        folder_path: Path,
        parent_id: Optional[str],
        level: int,
    ) -> Optional[str]:
        """Sync a folder and its contents recursively.

        Args:
            folder_path: Path to folder
            parent_id: Parent folder ID
            level: Nesting level

        Returns:
            Folder ID or None if skipped
        """
        folder_name = folder_path.name

        # Skip system folders
        if folder_name in SKIP_FOLDERS:
            return None

        try:
            # Calculate relative path from docs root
            rel_path = str(folder_path.relative_to(self.docs_root))
            if rel_path == ".":
                rel_path = ""

            # Generate folder code
            code = self._generate_folder_code(rel_path, folder_name)

            # Check if folder exists
            existing = AIDocsFolders.get_folder_by_code(code)

            # Detect session folder and extract metadata
            is_session = self._is_session_folder(folder_path)
            name, description = self._extract_folder_metadata(folder_path, is_session)
            icon = self._get_folder_icon(folder_name, is_session, level)

            form = FolderForm(
                code=code,
                name=name,
                description=description,
                icon=icon,
                root_path=rel_path or "root",
                parent_id=parent_id,
                level=level,
                sort_order=self._get_sort_order(folder_name),
                is_session_folder=is_session,
                is_public=True,
            )

            if existing:
                folder = AIDocsFolders.update_folder(existing.id, form)
                self.result.folders_updated += 1
                folder_id = existing.id
            else:
                folder = AIDocsFolders.insert_folder(form)
                self.result.folders_created += 1
                folder_id = folder.id if folder else None

            if not folder_id:
                self.result.errors.append(f"Failed to create/update folder: {rel_path}")
                return None

            self.folder_cache[rel_path] = folder_id

            # Sync files in this folder
            self._sync_files(folder_path, folder_id)

            # Recurse into subdirectories
            for child in sorted(folder_path.iterdir()):
                if child.is_dir():
                    self._sync_folder(child, folder_id, level + 1)

            return folder_id

        except Exception as e:
            log.exception(f"Error syncing folder {folder_path}: {e}")
            self.result.errors.append(f"Folder {folder_path}: {e}")
            return None

    def _sync_files(self, folder_path: Path, folder_id: str) -> None:
        """Sync files in a folder.

        Args:
            folder_path: Path to folder
            folder_id: Database folder ID
        """
        try:
            for file_path in sorted(folder_path.iterdir()):
                if not file_path.is_file():
                    continue

                filename = file_path.name

                # Skip system files
                if filename in SKIP_FILES or filename.startswith("."):
                    continue

                try:
                    rel_path = str(file_path.relative_to(self.docs_root))
                    extension = file_path.suffix.lower().lstrip(".")

                    # Get file type and preview method
                    file_type, preview_method = self._get_file_type(extension)

                    # Calculate file size and hash
                    file_size = file_path.stat().st_size
                    content_hash = self._calculate_hash(file_path)

                    # Check if file exists
                    existing = AIDocsFiles.get_file_by_path(rel_path)

                    if existing:
                        # Check if file changed (hash comparison)
                        if existing.content_hash != content_hash:
                            AIDocsFiles.update_file_hash(existing.id, content_hash, file_size)
                            self.result.files_updated += 1
                    else:
                        # Insert new file
                        AIDocsFiles.insert_file(
                            folder_id=folder_id,
                            filename=filename,
                            file_path=rel_path,
                            file_type=file_type.value,
                            preview_method=preview_method.value,
                            file_size=file_size,
                            content_hash=content_hash,
                        )
                        self.result.files_created += 1

                    self.result.total_files += 1
                    self.result.total_size += file_size

                except Exception as e:
                    log.warning(f"Error syncing file {file_path}: {e}")
                    self.result.errors.append(f"File {file_path}: {e}")

        except Exception as e:
            log.exception(f"Error syncing files in {folder_path}: {e}")
            self.result.errors.append(f"Files in {folder_path}: {e}")

    def _is_session_folder(self, folder_path: Path) -> bool:
        """Check if folder is a session folder.

        Session folders match pattern: YYYY-MM-DD_description

        Args:
            folder_path: Path to folder

        Returns:
            True if session folder
        """
        folder_name = folder_path.name

        # Check if in sessions directory
        if "sessions" not in str(folder_path):
            return False

        # Check date pattern
        pattern = r"^\d{4}-\d{2}-\d{2}_"
        return bool(re.match(pattern, folder_name))

    def _extract_folder_metadata(
        self, folder_path: Path, is_session: bool
    ) -> Tuple[str, Optional[str]]:
        """Extract folder name and description.

        For session folders, tries to read README.md for title/description.

        Args:
            folder_path: Path to folder
            is_session: Whether this is a session folder

        Returns:
            Tuple of (name, description)
        """
        folder_name = folder_path.name
        description = None

        if is_session:
            # Parse session folder name: YYYY-MM-DD_description
            match = re.match(r"^(\d{4}-\d{2}-\d{2})_(.+)$", folder_name)
            if match:
                date_str, name_part = match.groups()
                # Convert underscore to space and title case
                name = name_part.replace("_", " ").title()
                description = f"Session from {date_str}"

                # Try to read README.md for better description
                readme_path = folder_path / "README.md"
                if readme_path.exists():
                    try:
                        content = readme_path.read_text(encoding="utf-8", errors="ignore")
                        # Extract first heading
                        heading_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
                        if heading_match:
                            name = heading_match.group(1).strip()

                        # Extract first paragraph after heading
                        lines = content.split("\n")
                        for i, line in enumerate(lines):
                            if line.startswith("#"):
                                continue
                            if line.strip() and not line.startswith("-"):
                                description = line.strip()[:500]
                                break
                    except Exception as e:
                        log.debug(f"Could not read README.md: {e}")

                return name, description

        # Default: use folder name with underscores replaced
        return folder_name.replace("_", " ").title(), description

    def _get_folder_icon(self, folder_name: str, is_session: bool, level: int) -> str:
        """Get appropriate icon for folder.

        Args:
            folder_name: Name of folder
            is_session: Whether session folder
            level: Nesting level

        Returns:
            Emoji icon
        """
        folder_lower = folder_name.lower()

        # Session folders
        if is_session:
            return "📅"

        # Common folder names
        icon_map = {
            "sessions": "📆",
            "architecture": "🏗️",
            "guides": "📖",
            "tutorials": "📚",
            "api": "🔌",
            "analysis": "📊",
            "input": "📥",
            "output": "📤",
            "docs": "📑",
            "executive": "👔",
            "openproject": "📋",
            "kdnuggets": "🤖",
            "thenewstack": "📰",
        }

        for key, icon in icon_map.items():
            if key in folder_lower:
                return icon

        # Default by level
        level_icons = {1: "📁", 2: "📂", 3: "📁"}
        return level_icons.get(level, "📁")

    def _get_file_type(self, extension: str) -> Tuple[FileType, PreviewMethod]:
        """Get file type and preview method for extension.

        Args:
            extension: File extension (without dot)

        Returns:
            Tuple of (FileType, PreviewMethod)
        """
        return FILE_TYPE_MAP.get(
            extension.lower(),
            (FileType.OTHER, PreviewMethod.DOWNLOAD_ONLY)
        )

    def _calculate_hash(self, file_path: Path, chunk_size: int = 8192) -> str:
        """Calculate SHA256 hash of file.

        Args:
            file_path: Path to file
            chunk_size: Size of chunks to read

        Returns:
            Hex string of SHA256 hash
        """
        sha256 = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                while chunk := f.read(chunk_size):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except Exception as e:
            log.warning(f"Could not hash {file_path}: {e}")
            return ""

    def _generate_folder_code(self, rel_path: str, folder_name: str) -> str:
        """Generate unique folder code.

        Args:
            rel_path: Relative path from docs root
            folder_name: Folder name

        Returns:
            Unique code string
        """
        if not rel_path or rel_path == "root":
            return "root"

        # Use path with underscores instead of slashes
        code = rel_path.replace("/", "_").replace("\\", "_")
        # Remove special characters
        code = re.sub(r"[^a-zA-Z0-9_-]", "", code)
        # Limit length
        return code[:100]

    def _get_sort_order(self, folder_name: str) -> int:
        """Get sort order for folder.

        Args:
            folder_name: Folder name

        Returns:
            Sort order (lower = first)
        """
        folder_lower = folder_name.lower()

        # Priority folders
        priority = {
            "architecture": 1,
            "guides": 2,
            "tutorials": 3,
            "sessions": 4,
            "analysis": 5,
        }

        for key, order in priority.items():
            if key in folder_lower:
                return order

        return 100

    def _update_folder_stats(self) -> None:
        """Update file count and total size for all folders."""
        try:
            # Get all folders
            all_folders = AIDocsFolders.get_folder_tree()

            def update_stats(folder_id: str) -> Tuple[int, int]:
                """Recursively update stats, returns (file_count, total_size)."""
                files = AIDocsFiles.get_files_by_folder(folder_id)
                file_count = len(files)
                total_size = sum(f.file_size for f in files)

                # Add children stats
                folder = AIDocsFolders.get_folder_by_id(folder_id)
                if folder:
                    for child in AIDocsFolders.get_all_folders(parent_id=folder_id):
                        child_count, child_size = update_stats(child.id)
                        file_count += child_count
                        total_size += child_size

                    AIDocsFolders.update_folder_stats(folder_id, file_count, total_size)

                return file_count, total_size

            # Update from root folders
            for root_folder in all_folders:
                update_stats(root_folder.id)

        except Exception as e:
            log.exception(f"Error updating folder stats: {e}")


# Singleton instance
_sync_service: Optional[AIDocsSyncService] = None


def get_sync_service(docs_root: str = "/u01/apps/n9/docs") -> AIDocsSyncService:
    """Get or create sync service instance.

    Args:
        docs_root: Root path for documentation

    Returns:
        AIDocsSyncService instance
    """
    global _sync_service
    if _sync_service is None:
        _sync_service = AIDocsSyncService(docs_root)
    return _sync_service


def sync_docs(
    docs_root: str = "/u01/apps/n9/docs",
    user_id: Optional[str] = None,
    user_name: Optional[str] = None,
) -> SyncResult:
    """Run sync of docs directory.

    Args:
        docs_root: Root path for documentation
        user_id: User triggering sync
        user_name: User name for audit

    Returns:
        SyncResult with statistics
    """
    service = AIDocsSyncService(docs_root)
    return service.sync(user_id, user_name)
