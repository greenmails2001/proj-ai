"""
Artifacts - Claude-style artifacts with sub-blocks (contents)

Schema:
- Artifact: Main artifact linked to user, conversation, project
- ArtifactContent: Sub-blocks (mermaid, code, html) as children of Artifact

Supports types:
- text/html: HTML content
- text/mermaid: Mermaid diagrams
- text/markdown: Markdown content
- text/csv: CSV data
- image/svg+xml: SVG graphics
- application/vnd.code: Code snippets
- application/json: JSON data
- application/vnd.chart: Chart configurations
- application/vnd.react: React components

Features:
- Parent-child relationship (Artifact → ArtifactContent)
- Project inheritance from conversation
- Syntax highlighting metadata
- Group-based sharing
- Usage tracking
- Copy/download functionality
"""

import logging
import time
import uuid
import json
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
    Index,
)
from sqlalchemy.orm import Session, relationship

from open_webui.internal.db import Base, get_db
from open_webui.env import SRC_LOG_LEVELS
from open_webui.models.groups import Groups
from open_webui.models.users import Users, UserResponse

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])

####################
# DB Schema
####################


class Artifact(Base):
    """Reusable code/config artifacts"""

    __tablename__ = "artifact"

    id = Column(String, primary_key=True)
    owner_id = Column(String, ForeignKey("user.id"), nullable=False)

    # Content
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    type = Column(
        String(50), nullable=False
    )  # 'code', 'config', 'style', 'template', 'component', 'diagram', 'table', 'document', 'html', 'react'
    language = Column(String(50), nullable=True)  # 'python', 'javascript', 'css', etc.
    content = Column(Text, nullable=False)

    # Metadata
    usage_count = Column(Integer, default=0)
    created_at = Column(BigInteger)
    updated_at = Column(BigInteger)

    # New fields from database migration (2025-11-17)
    category = Column(String(50), nullable=True)  # 'learn', 'life', 'game', 'creative', 'outdoors'
    tags = Column(Text, nullable=True)  # JSON array stored as text: ["tag1", "tag2"]
    chat_id = Column(String(255), nullable=True)  # Associated chat session
    message_id = Column(String(255), nullable=True)  # Associated message
    version = Column(Integer, default=1)  # Artifact version number
    is_system = Column(Boolean, default=False)  # System template vs user artifact
    is_starred = Column(Boolean, default=False)  # User starred flag
    preview_url = Column(Text, nullable=True)  # Preview image URL

    # New fields (2025-12-05) - Project inheritance
    project_id = Column(String(255), nullable=True)  # Inherited from conversation's folder/project
    identifier = Column(String(255), nullable=True)  # Unique identifier within conversation (e.g., "chart-1")
    # metadata stored as JSONB in PostgreSQL, but Text in SQLAlchemy for compatibility

    __table_args__ = (
        Index("artifact_chat_id_idx", "chat_id"),
        Index("artifact_owner_id_idx", "owner_id"),
        Index("artifact_project_id_idx", "project_id"),
    )


class ArtifactContent(Base):
    """
    Sub-block content within an artifact (child table).

    Examples:
    - Mermaid diagram inside a LangGraph step
    - Code block inside a response
    - HTML visualization inside an artifact
    """

    __tablename__ = "artifact_content"

    id = Column(String, primary_key=True)
    artifact_id = Column(
        String, ForeignKey("artifact.id", ondelete="CASCADE"), nullable=False
    )

    # Content details
    content_type = Column(String(50), nullable=False)  # 'mermaid', 'code', 'html', 'svg', 'json'
    title = Column(String(255), nullable=True)  # Display title
    content = Column(Text, nullable=False)  # Actual content
    language = Column(String(50), nullable=True)  # For code: 'python', 'javascript', etc.

    # Metadata
    line_count = Column(Integer, default=0)  # Number of lines
    order_index = Column(Integer, default=0)  # Order within artifact
    is_collapsed = Column(Boolean, default=False)  # Default collapsed state

    # Source info (for LangGraph steps)
    step_id = Column(Integer, nullable=True)  # LangGraph step ID
    step_name = Column(String(255), nullable=True)  # Step name (e.g., "P01 Prompt Chaining")

    created_at = Column(BigInteger)
    updated_at = Column(BigInteger)

    __table_args__ = (
        Index("artifact_content_artifact_id_idx", "artifact_id"),
        Index("artifact_content_order_idx", "artifact_id", "order_index"),
    )


class ArtifactGroupPermission(Base):
    """RBAC: Artifact → Group permissions"""

    __tablename__ = "artifact_group_permission"

    artifact_id = Column(
        String, ForeignKey("artifact.id", ondelete="CASCADE"), primary_key=True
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


class ArtifactContentModel(BaseModel):
    """ArtifactContent data model (sub-block)"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    artifact_id: str
    content_type: str  # 'mermaid', 'code', 'html', 'svg', 'json'
    title: Optional[str] = None
    content: str
    language: Optional[str] = None
    line_count: int = 0
    order_index: int = 0
    is_collapsed: bool = False
    step_id: Optional[int] = None
    step_name: Optional[str] = None
    created_at: int
    updated_at: int


class ArtifactContentForm(BaseModel):
    """Form for creating/updating artifact content (sub-block)"""

    content_type: str = Field(..., pattern="^(mermaid|code|html|svg|json|markdown|text)$")
    title: Optional[str] = Field(None, max_length=255)
    content: str = Field(..., min_length=1)
    language: Optional[str] = None
    order_index: int = 0
    is_collapsed: bool = False
    step_id: Optional[int] = None
    step_name: Optional[str] = None


class ArtifactModel(BaseModel):
    """Artifact data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_id: str
    name: str
    description: Optional[str] = None
    type: str  # 'code', 'config', 'style', 'template', 'component', 'diagram', 'table', 'document', 'html', 'react'
    language: Optional[str] = None
    content: str
    usage_count: int = 0
    created_at: int
    updated_at: int

    # New fields (2025-11-17)
    category: Optional[str] = None  # 'learn', 'life', 'game', 'creative', 'outdoors'
    tags: Optional[List[str]] = None  # List of tags
    chat_id: Optional[str] = None  # Associated chat session
    message_id: Optional[str] = None  # Associated message
    version: int = 1  # Artifact version
    is_system: bool = False  # System template flag
    is_starred: bool = False  # User starred flag
    preview_url: Optional[str] = None  # Preview image URL

    # New fields (2025-12-05) - Project inheritance
    project_id: Optional[str] = None  # Inherited from conversation's folder/project
    identifier: Optional[str] = None  # Unique identifier within conversation


class ArtifactPermissions(BaseModel):
    """Permission flags"""

    can_view: bool = True
    can_use: bool = True
    can_edit: bool = False
    can_delete: bool = False


class ArtifactWithGroups(ArtifactModel):
    """Artifact with group information"""

    groups: List[Dict[str, Any]] = []
    permissions: ArtifactPermissions = Field(default_factory=ArtifactPermissions)
    owner: Optional[UserResponse] = None
    contents: List[ArtifactContentModel] = []  # Child sub-blocks


####################
# Forms
####################


class ArtifactForm(BaseModel):
    """Create/Update form"""

    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    type: str = Field(..., pattern="^(code|config|style|template|component|diagram|table|document|html|react|json|xml)$")
    language: Optional[str] = None
    content: str = Field(..., min_length=1)
    groups: Optional[List[Dict[str, Any]]] = None

    # New fields (2025-11-17)
    category: Optional[str] = Field(None, pattern="^(learn|life|game|creative|outdoors)$")
    tags: Optional[List[str]] = None
    chat_id: Optional[str] = None
    message_id: Optional[str] = None
    is_system: bool = False
    is_starred: bool = False
    preview_url: Optional[str] = None

    # New fields (2025-12-05) - Project inheritance
    project_id: Optional[str] = None
    identifier: Optional[str] = None
    contents: Optional[List[ArtifactContentForm]] = None  # Sub-blocks to create


class ArtifactUpdateForm(BaseModel):
    """Partial update form"""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    type: Optional[str] = Field(None, pattern="^(code|config|style|template|component)$")
    language: Optional[str] = None
    content: Optional[str] = Field(None, min_length=1)
    groups: Optional[List[Dict[str, Any]]] = None


####################
# Table Operations
####################


class ArtifactsTable:
    """Database operations for artifacts"""

    # Icon mapping for artifact types
    TYPE_ICONS = {
        "code": "📄",
        "config": "⚙️",
        "style": "🎨",
        "template": "📋",
        "component": "🧩",
    }

    def _can_user_access(
        self, user_id: str, artifact_id: str, permission: str = "view"
    ) -> bool:
        """Check if user has permission to access artifact"""
        with get_db() as db:
            # Check if user is owner
            artifact = (
                db.query(Artifact).filter_by(id=artifact_id, owner_id=user_id).first()
            )
            if artifact:
                return True

            # Check via group membership
            user_groups = Groups.get_groups_by_member_id(user_id)
            user_group_ids = [g.id for g in user_groups]

            if not user_group_ids:
                return False

            perms = (
                db.query(ArtifactGroupPermission)
                .filter(
                    ArtifactGroupPermission.artifact_id == artifact_id,
                    ArtifactGroupPermission.group_id.in_(user_group_ids),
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

    def insert_new_artifact(
        self, user_id: str, form_data: ArtifactForm
    ) -> Optional[ArtifactWithGroups]:
        """Create new artifact with optional sub-blocks (contents)"""
        with get_db() as db:
            artifact_id = str(uuid.uuid4())
            now = int(time.time())

            artifact = Artifact(
                id=artifact_id,
                owner_id=user_id,
                name=form_data.name,
                description=form_data.description,
                type=form_data.type,
                language=form_data.language,
                content=form_data.content,
                usage_count=0,
                created_at=now,
                updated_at=now,
                # New fields (2025-12-05)
                chat_id=form_data.chat_id,
                message_id=form_data.message_id,
                project_id=form_data.project_id,
                identifier=form_data.identifier,
                category=form_data.category,
                tags=json.dumps(form_data.tags) if form_data.tags else None,
                is_system=form_data.is_system,
                is_starred=form_data.is_starred,
                preview_url=form_data.preview_url,
            )

            try:
                db.add(artifact)
                db.commit()

                # Add group permissions
                if form_data.groups:
                    for group_data in form_data.groups:
                        group_id = group_data.get("group_id")
                        permissions = group_data.get("permissions", {})

                        perm = ArtifactGroupPermission(
                            artifact_id=artifact_id,
                            group_id=group_id,
                            can_view=permissions.get("can_view", True),
                            can_use=permissions.get("can_use", True),
                            can_edit=permissions.get("can_edit", False),
                            can_delete=permissions.get("can_delete", False),
                            granted_at=now,
                        )
                        db.add(perm)

                    db.commit()

                # Add sub-blocks (contents)
                if form_data.contents:
                    for idx, content_form in enumerate(form_data.contents):
                        content_id = str(uuid.uuid4())
                        line_count = len(content_form.content.split("\n"))

                        content = ArtifactContent(
                            id=content_id,
                            artifact_id=artifact_id,
                            content_type=content_form.content_type,
                            title=content_form.title,
                            content=content_form.content,
                            language=content_form.language,
                            line_count=line_count,
                            order_index=content_form.order_index if content_form.order_index else idx,
                            is_collapsed=content_form.is_collapsed,
                            step_id=content_form.step_id,
                            step_name=content_form.step_name,
                            created_at=now,
                            updated_at=now,
                        )
                        db.add(content)

                    db.commit()

                db.refresh(artifact)
                return self.get_artifact_by_id(artifact_id, user_id)

            except Exception as e:
                log.exception(f"Error creating artifact: {e}")
                db.rollback()
                return None

    def get_artifact_by_id(
        self, artifact_id: str, user_id: str
    ) -> Optional[ArtifactWithGroups]:
        """Get artifact by ID (with permission check)"""
        if not self._can_user_access(user_id, artifact_id, "view"):
            return None

        with get_db() as db:
            artifact = db.query(Artifact).filter_by(id=artifact_id).first()

            if not artifact:
                return None

            # Get owner info
            owner = Users.get_user_by_id(artifact.owner_id)

            # Get group permissions
            perms = (
                db.query(ArtifactGroupPermission)
                .filter_by(artifact_id=artifact_id)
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
            is_owner = artifact.owner_id == user_id
            user_permissions = ArtifactPermissions(
                can_view=True,
                can_use=is_owner or any(p.can_use for p in perms),
                can_edit=is_owner or any(p.can_edit for p in perms),
                can_delete=is_owner or any(p.can_delete for p in perms),
            )

            # Get contents (sub-blocks)
            contents_db = (
                db.query(ArtifactContent)
                .filter_by(artifact_id=artifact_id)
                .order_by(ArtifactContent.order_index)
                .all()
            )
            contents = [ArtifactContentModel.model_validate(c) for c in contents_db]

            return ArtifactWithGroups(
                **ArtifactModel.model_validate(artifact).model_dump(),
                groups=groups_data,
                permissions=user_permissions,
                owner=owner,
                contents=contents,
            )

    def get_artifacts_by_user_id(self, user_id: str) -> List[ArtifactWithGroups]:
        """Get all artifacts user can access"""
        with get_db() as db:
            # Get user's groups
            user_groups = Groups.get_groups_by_member_id(user_id)
            user_group_ids = [g.id for g in user_groups]

            # Get owned artifacts
            owned = db.query(Artifact).filter_by(owner_id=user_id).all()

            # Get shared artifacts via groups
            shared_ids = []
            if user_group_ids:
                perms = (
                    db.query(ArtifactGroupPermission)
                    .filter(
                        ArtifactGroupPermission.group_id.in_(user_group_ids),
                        ArtifactGroupPermission.can_view == True,
                    )
                    .all()
                )
                shared_ids = [p.artifact_id for p in perms]

            shared = []
            if shared_ids:
                shared = (
                    db.query(Artifact).filter(Artifact.id.in_(shared_ids)).all()
                )

            # Combine and deduplicate
            all_artifacts = {a.id: a for a in (list(owned) + list(shared))}

            # Build response with full details
            result = []
            for artifact in all_artifacts.values():
                artifact_with_groups = self.get_artifact_by_id(artifact.id, user_id)
                if artifact_with_groups:
                    result.append(artifact_with_groups)

            # Sort by type, then usage_count desc
            result.sort(key=lambda a: (a.type, -a.usage_count, a.name))

            return result

    def get_artifacts_by_type(
        self, user_id: str, artifact_type: str
    ) -> List[ArtifactWithGroups]:
        """Filter artifacts by type"""
        all_artifacts = self.get_artifacts_by_user_id(user_id)
        return [a for a in all_artifacts if a.type == artifact_type]

    def get_artifacts(
        self,
        db: Session,
        owner_id: Optional[str] = None,
        is_system: Optional[bool] = None,
        category: Optional[str] = None,
        is_starred: Optional[bool] = None,
        chat_id: Optional[str] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[ArtifactWithGroups]:
        """
        Get artifacts with optional filters.

        Args:
            db: Database session
            owner_id: Filter by owner (None = all system artifacts)
            is_system: Filter by system templates
            category: Filter by category
            is_starred: Filter by starred status
            chat_id: Filter by chat session
            search: Search in name, description, tags
            skip: Pagination offset
            limit: Pagination limit

        Returns:
            List of artifacts with group permissions
        """
        query = db.query(Artifact)

        # Filter by owner or system artifacts
        if owner_id is not None:
            query = query.filter(Artifact.owner_id == owner_id)

        # Filter by system status
        if is_system is not None:
            query = query.filter(Artifact.is_system == is_system)

        # Filter by category
        if category is not None:
            query = query.filter(Artifact.category == category)

        # Filter by starred status
        if is_starred is not None:
            query = query.filter(Artifact.is_starred == is_starred)

        # Filter by chat_id
        if chat_id is not None:
            query = query.filter(Artifact.chat_id == chat_id)

        # Search in name, description, tags
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                (Artifact.name.ilike(search_pattern))
                | (Artifact.description.ilike(search_pattern))
                | (Artifact.tags.ilike(search_pattern))
            )

        # Apply pagination
        query = query.offset(skip).limit(limit)

        # Execute query
        artifacts = query.all()

        # Convert to ArtifactWithGroups
        result = []
        for artifact in artifacts:
            # Get group permissions if owner_id specified
            if owner_id:
                artifact_detail = self.get_artifact_by_id(artifact.id, owner_id)
                if artifact_detail:
                    result.append(artifact_detail)
            else:
                # System artifacts - no owner check needed
                result.append(
                    ArtifactWithGroups(
                        id=artifact.id,
                        name=artifact.name,
                        type=artifact.type,
                        description=artifact.description,
                        content=artifact.content,
                        language=artifact.language,
                        category=artifact.category,
                        tags=artifact.tags,
                        icon=artifact.icon,
                        owner_id=artifact.owner_id,
                        is_system=artifact.is_system,
                        is_starred=artifact.is_starred,
                        usage_count=artifact.usage_count,
                        chat_id=artifact.chat_id,
                        created_at=artifact.created_at,
                        updated_at=artifact.updated_at,
                        groups=[],  # System artifacts have no group permissions
                    )
                )

        return result

    def update_artifact_by_id(
        self, artifact_id: str, user_id: str, form_data: ArtifactUpdateForm
    ) -> Optional[ArtifactWithGroups]:
        """Update artifact (requires edit permission)"""
        if not self._can_user_access(user_id, artifact_id, "edit"):
            return None

        with get_db() as db:
            artifact = db.query(Artifact).filter_by(id=artifact_id).first()

            if not artifact:
                return None

            try:
                # Update fields
                if form_data.name is not None:
                    artifact.name = form_data.name
                if form_data.description is not None:
                    artifact.description = form_data.description
                if form_data.type is not None:
                    artifact.type = form_data.type
                if form_data.language is not None:
                    artifact.language = form_data.language
                if form_data.content is not None:
                    artifact.content = form_data.content

                artifact.updated_at = int(time.time())

                # Update group permissions
                if form_data.groups is not None:
                    db.query(ArtifactGroupPermission).filter_by(
                        artifact_id=artifact_id
                    ).delete()

                    for group_data in form_data.groups:
                        group_id = group_data.get("group_id")
                        permissions = group_data.get("permissions", {})

                        perm = ArtifactGroupPermission(
                            artifact_id=artifact_id,
                            group_id=group_id,
                            can_view=permissions.get("can_view", True),
                            can_use=permissions.get("can_use", True),
                            can_edit=permissions.get("can_edit", False),
                            can_delete=permissions.get("can_delete", False),
                            granted_at=int(time.time()),
                        )
                        db.add(perm)

                db.commit()
                db.refresh(artifact)

                return self.get_artifact_by_id(artifact_id, user_id)

            except Exception as e:
                log.exception(f"Error updating artifact: {e}")
                db.rollback()
                return None

    def delete_artifact_by_id(self, artifact_id: str, user_id: str) -> bool:
        """Delete artifact (requires delete permission)"""
        if not self._can_user_access(user_id, artifact_id, "delete"):
            return False

        with get_db() as db:
            try:
                db.query(ArtifactGroupPermission).filter_by(
                    artifact_id=artifact_id
                ).delete()

                db.query(Artifact).filter_by(id=artifact_id).delete()

                db.commit()
                return True

            except Exception as e:
                log.exception(f"Error deleting artifact: {e}")
                db.rollback()
                return False

    def increment_usage_count(self, artifact_id: str) -> bool:
        """Track artifact usage"""
        with get_db() as db:
            try:
                artifact = db.query(Artifact).filter_by(id=artifact_id).first()

                if not artifact:
                    return False

                artifact.usage_count += 1
                artifact.updated_at = int(time.time())

                db.commit()
                return True

            except Exception as e:
                log.exception(f"Error incrementing usage count: {e}")
                db.rollback()
                return False

    def increment_usage(self, db: Session, artifact_id: str) -> bool:
        """Wrapper for increment_usage_count (router compatibility)"""
        return self.increment_usage_count(artifact_id)

    def toggle_star(
        self, db: Session, artifact_id: str, is_starred: bool
    ) -> Optional[ArtifactWithGroups]:
        """Toggle artifact star status"""
        try:
            artifact = db.query(Artifact).filter_by(id=artifact_id).first()

            if not artifact:
                return None

            artifact.is_starred = is_starred
            artifact.updated_at = int(time.time())

            db.commit()
            db.refresh(artifact)

            # Return artifact with group permissions
            return self.get_artifact_by_id(artifact.id, artifact.owner_id)

        except Exception as e:
            log.exception(f"Error toggling star: {e}")
            db.rollback()
            return None


Artifacts = ArtifactsTable()


####################
# ArtifactContents Table Operations
####################


class ArtifactContentsTable:
    """Database operations for artifact contents (sub-blocks)"""

    def insert_content(
        self, artifact_id: str, form_data: ArtifactContentForm
    ) -> Optional[ArtifactContentModel]:
        """Create a new content sub-block for an artifact"""
        with get_db() as db:
            content_id = str(uuid.uuid4())
            now = int(time.time())

            # Calculate line count
            line_count = len(form_data.content.split("\n"))

            content = ArtifactContent(
                id=content_id,
                artifact_id=artifact_id,
                content_type=form_data.content_type,
                title=form_data.title,
                content=form_data.content,
                language=form_data.language,
                line_count=line_count,
                order_index=form_data.order_index,
                is_collapsed=form_data.is_collapsed,
                step_id=form_data.step_id,
                step_name=form_data.step_name,
                created_at=now,
                updated_at=now,
            )

            try:
                db.add(content)
                db.commit()
                db.refresh(content)
                return ArtifactContentModel.model_validate(content)
            except Exception as e:
                log.exception(f"Error creating artifact content: {e}")
                db.rollback()
                return None

    def insert_contents_batch(
        self, artifact_id: str, contents: List[ArtifactContentForm]
    ) -> List[ArtifactContentModel]:
        """Create multiple content sub-blocks for an artifact (batch insert)"""
        with get_db() as db:
            now = int(time.time())
            result = []

            try:
                for idx, form_data in enumerate(contents):
                    content_id = str(uuid.uuid4())
                    line_count = len(form_data.content.split("\n"))

                    content = ArtifactContent(
                        id=content_id,
                        artifact_id=artifact_id,
                        content_type=form_data.content_type,
                        title=form_data.title,
                        content=form_data.content,
                        language=form_data.language,
                        line_count=line_count,
                        order_index=form_data.order_index if form_data.order_index else idx,
                        is_collapsed=form_data.is_collapsed,
                        step_id=form_data.step_id,
                        step_name=form_data.step_name,
                        created_at=now,
                        updated_at=now,
                    )
                    db.add(content)
                    result.append(content)

                db.commit()

                # Refresh and return models
                return [ArtifactContentModel.model_validate(c) for c in result]
            except Exception as e:
                log.exception(f"Error batch inserting artifact contents: {e}")
                db.rollback()
                return []

    def get_contents_by_artifact_id(
        self, artifact_id: str
    ) -> List[ArtifactContentModel]:
        """Get all contents for an artifact, ordered by order_index"""
        with get_db() as db:
            contents = (
                db.query(ArtifactContent)
                .filter_by(artifact_id=artifact_id)
                .order_by(ArtifactContent.order_index)
                .all()
            )
            return [ArtifactContentModel.model_validate(c) for c in contents]

    def get_content_by_id(
        self, content_id: str
    ) -> Optional[ArtifactContentModel]:
        """Get a specific content by ID"""
        with get_db() as db:
            content = db.query(ArtifactContent).filter_by(id=content_id).first()
            if content:
                return ArtifactContentModel.model_validate(content)
            return None

    def update_content(
        self, content_id: str, form_data: ArtifactContentForm
    ) -> Optional[ArtifactContentModel]:
        """Update an existing content sub-block"""
        with get_db() as db:
            content = db.query(ArtifactContent).filter_by(id=content_id).first()
            if not content:
                return None

            try:
                content.content_type = form_data.content_type
                content.title = form_data.title
                content.content = form_data.content
                content.language = form_data.language
                content.line_count = len(form_data.content.split("\n"))
                content.order_index = form_data.order_index
                content.is_collapsed = form_data.is_collapsed
                content.step_id = form_data.step_id
                content.step_name = form_data.step_name
                content.updated_at = int(time.time())

                db.commit()
                db.refresh(content)
                return ArtifactContentModel.model_validate(content)
            except Exception as e:
                log.exception(f"Error updating artifact content: {e}")
                db.rollback()
                return None

    def delete_content(self, content_id: str) -> bool:
        """Delete a content sub-block"""
        with get_db() as db:
            try:
                result = db.query(ArtifactContent).filter_by(id=content_id).delete()
                db.commit()
                return result > 0
            except Exception as e:
                log.exception(f"Error deleting artifact content: {e}")
                db.rollback()
                return False

    def delete_contents_by_artifact_id(self, artifact_id: str) -> bool:
        """Delete all contents for an artifact"""
        with get_db() as db:
            try:
                db.query(ArtifactContent).filter_by(artifact_id=artifact_id).delete()
                db.commit()
                return True
            except Exception as e:
                log.exception(f"Error deleting artifact contents: {e}")
                db.rollback()
                return False

    def reorder_contents(
        self, artifact_id: str, content_ids: List[str]
    ) -> bool:
        """Reorder contents by updating their order_index"""
        with get_db() as db:
            try:
                for idx, content_id in enumerate(content_ids):
                    content = (
                        db.query(ArtifactContent)
                        .filter_by(id=content_id, artifact_id=artifact_id)
                        .first()
                    )
                    if content:
                        content.order_index = idx
                        content.updated_at = int(time.time())

                db.commit()
                return True
            except Exception as e:
                log.exception(f"Error reordering artifact contents: {e}")
                db.rollback()
                return False


ArtifactContents = ArtifactContentsTable()
