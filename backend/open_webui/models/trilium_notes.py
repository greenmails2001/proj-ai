"""
Trilium-style Notes System - Models

Architecture mirrors TriliumNext with hierarchical tree structure,
cloning support, attributes, and multi-user sharing.

Tables (all with note_* prefix):
- note_notebook: Top-level containers (like OneNote notebooks)
- note_section: Tabs within notebooks (like OneNote sections)
- note_page: Individual notes (can be nested via note_page_branch)
- note_page_branch: Enables cloning (same page in multiple locations)
- note_page_content: Lazy-loaded content storage
- note_page_attribute: Labels and relations metadata
- note_page_revision: Version history
- note_notebook_share: Multi-user access control

PWA Support: All tables include proper timestamps for offline sync.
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
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import Session

from open_webui.internal.db import Base, get_db
from open_webui.env import SRC_LOG_LEVELS
from open_webui.models.users import Users, UserResponse

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])


####################
# DB Schema - SQLAlchemy Models
####################


class NoteNotebook(Base):
    """Top-level container (like OneNote Notebook)"""

    __tablename__ = "note_notebook"

    id = Column(String(36), primary_key=True)  # UUID
    user_id = Column(String(255), nullable=False, index=True)  # Owner

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)  # Emoji or icon class
    color = Column(String(20), nullable=True)  # Hex color
    position = Column(Integer, default=0)  # Sort order

    is_deleted = Column(Boolean, default=False)
    is_pinned = Column(Boolean, default=False)

    meta = Column(Text, nullable=True)  # JSON metadata

    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class NoteSection(Base):
    """Tab within notebook (like OneNote Section)"""

    __tablename__ = "note_section"

    id = Column(String(36), primary_key=True)  # UUID
    notebook_id = Column(String(36), nullable=False, index=True)  # FK to note_notebook

    title = Column(String(255), nullable=False)
    color = Column(String(20), nullable=True)  # Tab color
    icon = Column(String(50), nullable=True)
    position = Column(Integer, default=0)  # Tab order

    is_deleted = Column(Boolean, default=False)

    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class NotePage(Base):
    """Individual note (content stored separately)"""

    __tablename__ = "note_page"

    id = Column(String(36), primary_key=True)  # UUID

    title = Column(String(500), nullable=False)
    type = Column(String(50), default="text")  # text, code, canvas, mindmap, relation-map
    mime = Column(String(100), default="text/html")

    is_protected = Column(Boolean, default=False)  # Encrypted
    is_deleted = Column(Boolean, default=False)
    is_pinned = Column(Boolean, default=False)

    # Denormalized for quick access (actual owner via notebook)
    created_by = Column(String(255), nullable=True)

    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class NotePageBranch(Base):
    """Enables cloning (same page, multiple locations)"""

    __tablename__ = "note_page_branch"

    id = Column(String(36), primary_key=True)  # UUID

    page_id = Column(String(36), nullable=False, index=True)  # FK to note_page
    section_id = Column(String(36), nullable=False, index=True)  # FK to note_section
    parent_id = Column(String(36), nullable=True, index=True)  # NULL=root, or page_id for nesting

    prefix = Column(String(100), nullable=True)  # Location-specific display prefix
    position = Column(Integer, default=0)  # Sort order among siblings
    is_expanded = Column(Boolean, default=True)  # Tree state

    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)

    __table_args__ = (
        # Prevent duplicate clones in same location
        UniqueConstraint("page_id", "section_id", "parent_id", name="uq_note_page_branch_location"),
    )


class NotePageContent(Base):
    """Separate content for lazy-loading"""

    __tablename__ = "note_page_content"

    id = Column(String(36), primary_key=True)  # UUID
    page_id = Column(String(36), nullable=False, index=True)  # FK to note_page

    content_html = Column(Text, nullable=True)  # Rendered HTML
    content_json = Column(Text, nullable=True)  # TipTap/ProseMirror JSON
    content_md = Column(Text, nullable=True)  # Markdown source

    # Full-text search
    search_text = Column(Text, nullable=True)  # Plain text for search
    # Note: search_vector (tsvector) added via migration 034

    # Chunking metadata (migration 035)
    total_chunks = Column(Integer, default=1)  # Number of content chunks
    total_size = Column(Integer, default=0)  # Total content size in bytes
    preview_html = Column(Text, nullable=True)  # Short preview for fast initial load
    is_chunked = Column(Boolean, default=False)  # Whether content is split into chunks
    cache_version = Column(Integer, default=1)  # Cache invalidation version

    created_at = Column(BigInteger, nullable=False)


class NotePageAttribute(Base):
    """Labels and Relations (like Trilium)"""

    __tablename__ = "note_page_attribute"

    id = Column(String(36), primary_key=True)  # UUID
    page_id = Column(String(36), nullable=False, index=True)  # FK to note_page

    type = Column(String(20), nullable=False)  # 'label' or 'relation'
    name = Column(String(255), nullable=False, index=True)  # Attribute key
    value = Column(Text, nullable=True)  # For label: value, for relation: target page_id

    is_inheritable = Column(Boolean, default=False)  # Inherit to children
    position = Column(Integer, default=0)

    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)

    __table_args__ = (
        Index("idx_note_page_attribute_page_type_name", "page_id", "type", "name"),
    )


class NotePageRevision(Base):
    """Version history"""

    __tablename__ = "note_page_revision"

    id = Column(String(36), primary_key=True)  # UUID
    page_id = Column(String(36), nullable=False, index=True)  # FK to note_page

    title = Column(String(500), nullable=False)
    content_html = Column(Text, nullable=True)
    content_json = Column(Text, nullable=True)

    revision_num = Column(Integer, default=1)
    created_by = Column(String(255), nullable=True)

    created_at = Column(BigInteger, nullable=False)


class NoteNotebookShare(Base):
    """Multi-user access control"""

    __tablename__ = "note_notebook_share"

    id = Column(String(36), primary_key=True)  # UUID
    notebook_id = Column(String(36), nullable=False, index=True)  # FK to note_notebook
    user_id = Column(String(255), nullable=False, index=True)  # Shared with user

    permission = Column(String(20), default="read")  # read, write, admin

    shared_by = Column(String(255), nullable=True)  # Who shared
    created_at = Column(BigInteger, nullable=False)

    __table_args__ = (
        # Unique per user per notebook
        UniqueConstraint("notebook_id", "user_id", name="uq_note_notebook_share_user"),
    )


class NoteUserState(Base):
    """User state for persisting open tabs across sessions/devices"""

    __tablename__ = "note_user_state"

    id = Column(String(36), primary_key=True)  # UUID
    user_id = Column(String(255), nullable=False, unique=True, index=True)  # One per user

    # JSON array of open tabs: [{id, pageId, notebookId, sectionId, title, icon}]
    open_tabs = Column(Text, nullable=True)
    active_tab_id = Column(String(100), nullable=True)  # Currently active tab ID

    # Other UI state could be stored here
    sidebar_collapsed = Column(Boolean, default=False)
    last_notebook_id = Column(String(36), nullable=True)  # Last viewed notebook
    last_section_id = Column(String(36), nullable=True)  # Last viewed section

    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


####################
# Pydantic Models
####################


class NoteNotebookModel(BaseModel):
    """Notebook data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    title: str
    description: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    position: int = 0
    is_deleted: bool = False
    is_pinned: bool = False
    meta: Optional[dict] = None
    created_at: int
    updated_at: int


class NoteSectionModel(BaseModel):
    """Section data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    notebook_id: str
    title: str
    color: Optional[str] = None
    icon: Optional[str] = None
    position: int = 0
    is_deleted: bool = False
    created_at: int
    updated_at: int


class NotePageModel(BaseModel):
    """Page data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    type: str = "text"
    mime: str = "text/html"
    is_protected: bool = False
    is_deleted: bool = False
    is_pinned: bool = False
    created_by: Optional[str] = None
    created_at: int
    updated_at: int


class NotePageBranchModel(BaseModel):
    """Branch data model (for cloning)"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    page_id: str
    section_id: str
    parent_id: Optional[str] = None
    prefix: Optional[str] = None
    position: int = 0
    is_expanded: bool = True
    created_at: int
    updated_at: int


class NotePageContentModel(BaseModel):
    """Content data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    page_id: str
    content_html: Optional[str] = None
    content_json: Optional[str] = None
    content_md: Optional[str] = None
    search_text: Optional[str] = None
    created_at: int


class NotePageAttributeModel(BaseModel):
    """Attribute data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    page_id: str
    type: str  # 'label' or 'relation'
    name: str
    value: Optional[str] = None
    is_inheritable: bool = False
    position: int = 0
    created_at: int
    updated_at: int


class NotePageRevisionModel(BaseModel):
    """Revision data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    page_id: str
    title: str
    content_html: Optional[str] = None
    content_json: Optional[str] = None
    revision_num: int = 1
    created_by: Optional[str] = None
    created_at: int


class NoteNotebookShareModel(BaseModel):
    """Share data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    notebook_id: str
    user_id: str
    permission: str = "read"
    shared_by: Optional[str] = None
    created_at: int


class NoteOpenTab(BaseModel):
    """Single open tab data"""
    id: str  # Tab ID (client-generated)
    pageId: str
    notebookId: str
    sectionId: str
    title: str
    icon: Optional[str] = None


class NoteUserStateModel(BaseModel):
    """User state data model"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    open_tabs: List[NoteOpenTab] = []  # Parsed from JSON
    active_tab_id: Optional[str] = None
    sidebar_collapsed: bool = False
    last_notebook_id: Optional[str] = None
    last_section_id: Optional[str] = None
    created_at: int
    updated_at: int


class NoteUserStateUpdateForm(BaseModel):
    """Update user state form"""
    open_tabs: Optional[List[NoteOpenTab]] = None
    active_tab_id: Optional[str] = None
    sidebar_collapsed: Optional[bool] = None
    last_notebook_id: Optional[str] = None
    last_section_id: Optional[str] = None


####################
# Extended Models (with relationships)
####################


class NoteNotebookWithSections(NoteNotebookModel):
    """Notebook with sections"""
    sections: List[NoteSectionModel] = []
    owner: Optional[UserResponse] = None
    shared_users: List[NoteNotebookShareModel] = []


class NoteSectionWithPages(NoteSectionModel):
    """Section with pages (tree structure)"""
    pages: List["NotePageWithBranch"] = []


class NotePageWithBranch(NotePageModel):
    """Page with branch info and content"""
    branch: Optional[NotePageBranchModel] = None
    content: Optional[NotePageContentModel] = None
    children: List["NotePageWithBranch"] = []
    attributes: List[NotePageAttributeModel] = []


class NotePageWithRevisions(NotePageModel):
    """Page with revision history"""
    revisions: List[NotePageRevisionModel] = []


class NoteSearchResult(BaseModel):
    """Full-text search result"""
    page: NotePageModel
    notebook_title: str
    section_title: str
    snippet: str
    rank: float


####################
# Forms
####################


class NoteNotebookForm(BaseModel):
    """Create/Update notebook form"""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    icon: Optional[str] = Field(None, max_length=50)
    color: Optional[str] = Field(None, max_length=20)
    position: int = 0
    is_pinned: bool = False
    meta: Optional[dict] = None


class NoteNotebookUpdateForm(BaseModel):
    """Partial update notebook form"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    icon: Optional[str] = Field(None, max_length=50)
    color: Optional[str] = Field(None, max_length=20)
    position: Optional[int] = None
    is_pinned: Optional[bool] = None
    is_deleted: Optional[bool] = None
    meta: Optional[dict] = None


class NoteSectionForm(BaseModel):
    """Create/Update section form"""
    notebook_id: str
    title: str = Field(..., min_length=1, max_length=255)
    color: Optional[str] = Field(None, max_length=20)
    icon: Optional[str] = Field(None, max_length=50)
    position: int = 0


class NoteSectionUpdateForm(BaseModel):
    """Partial update section form"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    color: Optional[str] = Field(None, max_length=20)
    icon: Optional[str] = Field(None, max_length=50)
    position: Optional[int] = None
    is_deleted: Optional[bool] = None


class NotePageForm(BaseModel):
    """Create page form"""
    section_id: str  # Where to create the page
    parent_id: Optional[str] = None  # Parent page for nesting
    title: str = Field(..., min_length=1, max_length=500)
    type: str = Field(default="text", pattern="^(text|code|canvas|mindmap|relation-map)$")
    mime: str = "text/html"
    content_html: Optional[str] = None
    content_json: Optional[str] = None
    content_md: Optional[str] = None


class NotePageUpdateForm(BaseModel):
    """Partial update page form"""
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    type: Optional[str] = Field(None, pattern="^(text|code|canvas|mindmap|relation-map)$")
    mime: Optional[str] = None
    is_protected: Optional[bool] = None
    is_pinned: Optional[bool] = None
    is_deleted: Optional[bool] = None


class NotePageContentForm(BaseModel):
    """Update content form"""
    content_html: Optional[str] = None
    content_json: Optional[str] = None
    content_md: Optional[str] = None


class NotePageCloneForm(BaseModel):
    """Clone page to another location"""
    page_id: str
    target_section_id: str
    target_parent_id: Optional[str] = None
    prefix: Optional[str] = None


class NotePageMoveForm(BaseModel):
    """Move page to another location"""
    branch_id: str
    target_section_id: str
    target_parent_id: Optional[str] = None
    position: int = 0


class NotePageAttributeForm(BaseModel):
    """Create/Update attribute form"""
    page_id: str
    type: str = Field(..., pattern="^(label|relation)$")
    name: str = Field(..., min_length=1, max_length=255)
    value: Optional[str] = None
    is_inheritable: bool = False
    position: int = 0


class NoteNotebookShareForm(BaseModel):
    """Share notebook form"""
    notebook_id: str
    user_id: str
    permission: str = Field(default="read", pattern="^(read|write|admin)$")


class NoteSearchForm(BaseModel):
    """Full-text search form"""
    query: str = Field(..., min_length=1)
    notebook_ids: Optional[List[str]] = None  # Filter by notebooks
    limit: int = Field(default=50, le=100)


####################
# Table Operations
####################


class NoteNotebooksTable:
    """Database operations for notebooks"""

    def create_notebook(
        self, user_id: str, form_data: NoteNotebookForm
    ) -> Optional[NoteNotebookModel]:
        """Create a new notebook"""
        with get_db() as db:
            notebook_id = str(uuid.uuid4())
            now = int(time.time())

            # Parse meta to JSON string if dict
            meta_str = json.dumps(form_data.meta) if form_data.meta else None

            notebook = NoteNotebook(
                id=notebook_id,
                user_id=user_id,
                title=form_data.title,
                description=form_data.description,
                icon=form_data.icon,
                color=form_data.color,
                position=form_data.position,
                is_pinned=form_data.is_pinned,
                meta=meta_str,
                is_deleted=False,
                created_at=now,
                updated_at=now,
            )

            try:
                db.add(notebook)
                db.commit()
                db.refresh(notebook)
                return self._to_model(notebook)
            except Exception as e:
                log.exception(f"Error creating notebook: {e}")
                db.rollback()
                return None

    def get_notebooks_by_user_id(
        self, user_id: str, include_shared: bool = True, include_deleted: bool = False
    ) -> List[NoteNotebookModel]:
        """Get all notebooks user can access"""
        with get_db() as db:
            # Get owned notebooks
            query = db.query(NoteNotebook).filter(NoteNotebook.user_id == user_id)
            if not include_deleted:
                query = query.filter(NoteNotebook.is_deleted == False)

            owned = query.order_by(NoteNotebook.position, NoteNotebook.title).all()

            # Get shared notebooks
            shared = []
            if include_shared:
                shared_ids = (
                    db.query(NoteNotebookShare.notebook_id)
                    .filter(NoteNotebookShare.user_id == user_id)
                    .all()
                )
                shared_ids = [s[0] for s in shared_ids]

                if shared_ids:
                    shared_query = db.query(NoteNotebook).filter(
                        NoteNotebook.id.in_(shared_ids)
                    )
                    if not include_deleted:
                        shared_query = shared_query.filter(NoteNotebook.is_deleted == False)
                    shared = shared_query.all()

            # Combine and deduplicate
            all_notebooks = {n.id: n for n in (list(owned) + list(shared))}
            return [self._to_model(n) for n in all_notebooks.values()]

    def get_notebook_by_id(self, notebook_id: str) -> Optional[NoteNotebookModel]:
        """Get notebook by ID"""
        with get_db() as db:
            notebook = db.query(NoteNotebook).filter(NoteNotebook.id == notebook_id).first()
            return self._to_model(notebook) if notebook else None

    def get_notebook_with_sections(
        self, notebook_id: str, user_id: str
    ) -> Optional[NoteNotebookWithSections]:
        """Get notebook with sections and sharing info"""
        with get_db() as db:
            notebook = db.query(NoteNotebook).filter(NoteNotebook.id == notebook_id).first()
            if not notebook:
                return None

            # Check access
            if not self._can_access(db, notebook_id, user_id, "read"):
                return None

            # Get sections
            sections = (
                db.query(NoteSection)
                .filter(
                    NoteSection.notebook_id == notebook_id,
                    NoteSection.is_deleted == False,
                )
                .order_by(NoteSection.position, NoteSection.title)
                .all()
            )

            # Get owner info and convert to UserResponse
            owner_model = Users.get_user_by_id(notebook.user_id)
            owner = None
            if owner_model:
                owner = UserResponse(
                    id=owner_model.id,
                    name=owner_model.name,
                    email=owner_model.email,
                    role=owner_model.role,
                    profile_image_url=owner_model.profile_image_url,
                )

            # Get shared users
            shares = (
                db.query(NoteNotebookShare)
                .filter(NoteNotebookShare.notebook_id == notebook_id)
                .all()
            )

            return NoteNotebookWithSections(
                **self._to_model(notebook).model_dump(),
                sections=[NoteSectionModel.model_validate(s) for s in sections],
                owner=owner,
                shared_users=[NoteNotebookShareModel.model_validate(sh) for sh in shares],
            )

    def update_notebook(
        self, notebook_id: str, user_id: str, form_data: NoteNotebookUpdateForm
    ) -> Optional[NoteNotebookModel]:
        """Update notebook"""
        with get_db() as db:
            if not self._can_access(db, notebook_id, user_id, "write"):
                return None

            notebook = db.query(NoteNotebook).filter(NoteNotebook.id == notebook_id).first()
            if not notebook:
                return None

            try:
                update_data = form_data.model_dump(exclude_unset=True)

                for key, value in update_data.items():
                    if key == "meta" and value is not None:
                        setattr(notebook, key, json.dumps(value))
                    else:
                        setattr(notebook, key, value)

                notebook.updated_at = int(time.time())
                db.commit()
                db.refresh(notebook)
                return self._to_model(notebook)
            except Exception as e:
                log.exception(f"Error updating notebook: {e}")
                db.rollback()
                return None

    def delete_notebook(self, notebook_id: str, user_id: str, hard_delete: bool = False) -> bool:
        """Delete notebook (soft or hard)"""
        with get_db() as db:
            if not self._can_access(db, notebook_id, user_id, "admin"):
                return False

            notebook = db.query(NoteNotebook).filter(NoteNotebook.id == notebook_id).first()
            if not notebook:
                return False

            try:
                if hard_delete:
                    # Delete all related data
                    sections = db.query(NoteSection).filter(
                        NoteSection.notebook_id == notebook_id
                    ).all()
                    section_ids = [s.id for s in sections]

                    if section_ids:
                        # Get all branches in these sections
                        branches = db.query(NotePageBranch).filter(
                            NotePageBranch.section_id.in_(section_ids)
                        ).all()
                        page_ids = list(set([b.page_id for b in branches]))

                        # Delete in order
                        db.query(NotePageBranch).filter(
                            NotePageBranch.section_id.in_(section_ids)
                        ).delete(synchronize_session=False)

                        if page_ids:
                            db.query(NotePageContent).filter(
                                NotePageContent.page_id.in_(page_ids)
                            ).delete(synchronize_session=False)
                            db.query(NotePageAttribute).filter(
                                NotePageAttribute.page_id.in_(page_ids)
                            ).delete(synchronize_session=False)
                            db.query(NotePageRevision).filter(
                                NotePageRevision.page_id.in_(page_ids)
                            ).delete(synchronize_session=False)
                            db.query(NotePage).filter(
                                NotePage.id.in_(page_ids)
                            ).delete(synchronize_session=False)

                        db.query(NoteSection).filter(
                            NoteSection.notebook_id == notebook_id
                        ).delete(synchronize_session=False)

                    db.query(NoteNotebookShare).filter(
                        NoteNotebookShare.notebook_id == notebook_id
                    ).delete(synchronize_session=False)

                    db.query(NoteNotebook).filter(
                        NoteNotebook.id == notebook_id
                    ).delete(synchronize_session=False)
                else:
                    # Soft delete
                    notebook.is_deleted = True
                    notebook.updated_at = int(time.time())

                db.commit()
                return True
            except Exception as e:
                log.exception(f"Error deleting notebook: {e}")
                db.rollback()
                return False

    def share_notebook(
        self, notebook_id: str, user_id: str, form_data: NoteNotebookShareForm
    ) -> Optional[NoteNotebookShareModel]:
        """Share notebook with another user"""
        with get_db() as db:
            if not self._can_access(db, notebook_id, user_id, "admin"):
                return None

            share_id = str(uuid.uuid4())
            now = int(time.time())

            # Check if already shared
            existing = (
                db.query(NoteNotebookShare)
                .filter(
                    NoteNotebookShare.notebook_id == form_data.notebook_id,
                    NoteNotebookShare.user_id == form_data.user_id,
                )
                .first()
            )

            if existing:
                # Update permission
                existing.permission = form_data.permission
                db.commit()
                db.refresh(existing)
                return NoteNotebookShareModel.model_validate(existing)

            share = NoteNotebookShare(
                id=share_id,
                notebook_id=form_data.notebook_id,
                user_id=form_data.user_id,
                permission=form_data.permission,
                shared_by=user_id,
                created_at=now,
            )

            try:
                db.add(share)
                db.commit()
                db.refresh(share)
                return NoteNotebookShareModel.model_validate(share)
            except Exception as e:
                log.exception(f"Error sharing notebook: {e}")
                db.rollback()
                return None

    def unshare_notebook(self, notebook_id: str, target_user_id: str, user_id: str) -> bool:
        """Remove sharing for a user"""
        with get_db() as db:
            if not self._can_access(db, notebook_id, user_id, "admin"):
                return False

            try:
                db.query(NoteNotebookShare).filter(
                    NoteNotebookShare.notebook_id == notebook_id,
                    NoteNotebookShare.user_id == target_user_id,
                ).delete()
                db.commit()
                return True
            except Exception as e:
                log.exception(f"Error unsharing notebook: {e}")
                db.rollback()
                return False

    def _can_access(
        self, db: Session, notebook_id: str, user_id: str, permission: str = "read"
    ) -> bool:
        """Check if user can access notebook"""
        notebook = db.query(NoteNotebook).filter(NoteNotebook.id == notebook_id).first()
        if not notebook:
            return False

        # Owner has all permissions
        if notebook.user_id == user_id:
            return True

        # Check shared permissions
        share = (
            db.query(NoteNotebookShare)
            .filter(
                NoteNotebookShare.notebook_id == notebook_id,
                NoteNotebookShare.user_id == user_id,
            )
            .first()
        )

        if not share:
            return False

        # Permission hierarchy: admin > write > read
        if permission == "read":
            return share.permission in ["read", "write", "admin"]
        elif permission == "write":
            return share.permission in ["write", "admin"]
        elif permission == "admin":
            return share.permission == "admin"

        return False

    def _to_model(self, notebook: NoteNotebook) -> NoteNotebookModel:
        """Convert DB model to Pydantic model"""
        data = {
            "id": notebook.id,
            "user_id": notebook.user_id,
            "title": notebook.title,
            "description": notebook.description,
            "icon": notebook.icon,
            "color": notebook.color,
            "position": notebook.position,
            "is_deleted": notebook.is_deleted,
            "is_pinned": notebook.is_pinned,
            "meta": json.loads(notebook.meta) if notebook.meta else None,
            "created_at": notebook.created_at,
            "updated_at": notebook.updated_at,
        }
        return NoteNotebookModel(**data)


class NoteSectionsTable:
    """Database operations for sections"""

    def create_section(
        self, user_id: str, form_data: NoteSectionForm
    ) -> Optional[NoteSectionModel]:
        """Create a new section"""
        with get_db() as db:
            # Check notebook access
            if not NoteNotebooks._can_access(db, form_data.notebook_id, user_id, "write"):
                return None

            section_id = str(uuid.uuid4())
            now = int(time.time())

            section = NoteSection(
                id=section_id,
                notebook_id=form_data.notebook_id,
                title=form_data.title,
                color=form_data.color,
                icon=form_data.icon,
                position=form_data.position,
                is_deleted=False,
                created_at=now,
                updated_at=now,
            )

            try:
                db.add(section)
                db.commit()
                db.refresh(section)
                return NoteSectionModel.model_validate(section)
            except Exception as e:
                log.exception(f"Error creating section: {e}")
                db.rollback()
                return None

    def get_sections_by_notebook_id(
        self, notebook_id: str, user_id: str, include_deleted: bool = False
    ) -> List[NoteSectionModel]:
        """Get all sections in a notebook"""
        with get_db() as db:
            if not NoteNotebooks._can_access(db, notebook_id, user_id, "read"):
                return []

            query = db.query(NoteSection).filter(NoteSection.notebook_id == notebook_id)
            if not include_deleted:
                query = query.filter(NoteSection.is_deleted == False)

            sections = query.order_by(NoteSection.position, NoteSection.title).all()
            return [NoteSectionModel.model_validate(s) for s in sections]

    def get_section_by_id(self, section_id: str) -> Optional[NoteSectionModel]:
        """Get section by ID"""
        with get_db() as db:
            section = db.query(NoteSection).filter(NoteSection.id == section_id).first()
            return NoteSectionModel.model_validate(section) if section else None

    def update_section(
        self, section_id: str, user_id: str, form_data: NoteSectionUpdateForm
    ) -> Optional[NoteSectionModel]:
        """Update section"""
        with get_db() as db:
            section = db.query(NoteSection).filter(NoteSection.id == section_id).first()
            if not section:
                return None

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return None

            try:
                update_data = form_data.model_dump(exclude_unset=True)
                for key, value in update_data.items():
                    setattr(section, key, value)

                section.updated_at = int(time.time())
                db.commit()
                db.refresh(section)
                return NoteSectionModel.model_validate(section)
            except Exception as e:
                log.exception(f"Error updating section: {e}")
                db.rollback()
                return None

    def delete_section(self, section_id: str, user_id: str, hard_delete: bool = False) -> bool:
        """Delete section (soft or hard)"""
        with get_db() as db:
            section = db.query(NoteSection).filter(NoteSection.id == section_id).first()
            if not section:
                return False

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return False

            try:
                if hard_delete:
                    # Delete all branches in this section
                    branches = db.query(NotePageBranch).filter(
                        NotePageBranch.section_id == section_id
                    ).all()
                    page_ids = list(set([b.page_id for b in branches]))

                    db.query(NotePageBranch).filter(
                        NotePageBranch.section_id == section_id
                    ).delete(synchronize_session=False)

                    # Delete orphan pages (pages that have no other branches)
                    for page_id in page_ids:
                        other_branches = (
                            db.query(NotePageBranch)
                            .filter(NotePageBranch.page_id == page_id)
                            .count()
                        )
                        if other_branches == 0:
                            db.query(NotePageContent).filter(
                                NotePageContent.page_id == page_id
                            ).delete(synchronize_session=False)
                            db.query(NotePageAttribute).filter(
                                NotePageAttribute.page_id == page_id
                            ).delete(synchronize_session=False)
                            db.query(NotePageRevision).filter(
                                NotePageRevision.page_id == page_id
                            ).delete(synchronize_session=False)
                            db.query(NotePage).filter(
                                NotePage.id == page_id
                            ).delete(synchronize_session=False)

                    db.query(NoteSection).filter(
                        NoteSection.id == section_id
                    ).delete(synchronize_session=False)
                else:
                    section.is_deleted = True
                    section.updated_at = int(time.time())

                db.commit()
                return True
            except Exception as e:
                log.exception(f"Error deleting section: {e}")
                db.rollback()
                return False


class NotePagesTable:
    """Database operations for pages"""

    def create_page(
        self, user_id: str, form_data: NotePageForm
    ) -> Optional[NotePageWithBranch]:
        """Create a new page with branch and content"""
        with get_db() as db:
            # Get section and check notebook access
            section = db.query(NoteSection).filter(NoteSection.id == form_data.section_id).first()
            if not section:
                return None

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return None

            page_id = str(uuid.uuid4())
            branch_id = str(uuid.uuid4())
            content_id = str(uuid.uuid4())
            now = int(time.time())

            # Create page
            page = NotePage(
                id=page_id,
                title=form_data.title,
                type=form_data.type,
                mime=form_data.mime,
                created_by=user_id,
                is_protected=False,
                is_deleted=False,
                is_pinned=False,
                created_at=now,
                updated_at=now,
            )

            # Create branch (location in tree)
            branch = NotePageBranch(
                id=branch_id,
                page_id=page_id,
                section_id=form_data.section_id,
                parent_id=form_data.parent_id,
                position=0,
                is_expanded=True,
                created_at=now,
                updated_at=now,
            )

            # Create content (lazy-loaded)
            search_text = self._extract_search_text(
                form_data.content_html, form_data.content_md
            )
            content = NotePageContent(
                id=content_id,
                page_id=page_id,
                content_html=form_data.content_html,
                content_json=form_data.content_json,
                content_md=form_data.content_md,
                search_text=search_text,
                created_at=now,
            )

            try:
                db.add(page)
                db.add(branch)
                db.add(content)
                db.commit()

                return NotePageWithBranch(
                    **NotePageModel.model_validate(page).model_dump(),
                    branch=NotePageBranchModel.model_validate(branch),
                    content=NotePageContentModel.model_validate(content),
                )
            except Exception as e:
                log.exception(f"Error creating page: {e}")
                db.rollback()
                return None

    def get_pages_by_section_id(
        self, section_id: str, user_id: str, parent_id: Optional[str] = None
    ) -> List[NotePageWithBranch]:
        """Get pages in a section (optionally filtered by parent for tree)"""
        with get_db() as db:
            section = db.query(NoteSection).filter(NoteSection.id == section_id).first()
            if not section:
                return []

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "read"):
                return []

            # Get branches
            query = db.query(NotePageBranch).filter(NotePageBranch.section_id == section_id)
            if parent_id is not None:
                query = query.filter(NotePageBranch.parent_id == parent_id)
            else:
                query = query.filter(NotePageBranch.parent_id.is_(None))

            branches = query.order_by(NotePageBranch.position).all()

            results = []
            for branch in branches:
                page = db.query(NotePage).filter(
                    NotePage.id == branch.page_id,
                    NotePage.is_deleted == False,
                ).first()

                if page:
                    results.append(NotePageWithBranch(
                        **NotePageModel.model_validate(page).model_dump(),
                        branch=NotePageBranchModel.model_validate(branch),
                    ))

            return results

    def get_page_by_id(self, page_id: str, user_id: str) -> Optional[NotePageWithBranch]:
        """Get page by ID with content"""
        with get_db() as db:
            page = db.query(NotePage).filter(NotePage.id == page_id).first()
            if not page:
                return None

            # Get first branch to check access
            branch = db.query(NotePageBranch).filter(NotePageBranch.page_id == page_id).first()
            if not branch:
                return None

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return None

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "read"):
                return None

            # Get content
            content = db.query(NotePageContent).filter(
                NotePageContent.page_id == page_id
            ).first()

            # Get attributes
            attributes = (
                db.query(NotePageAttribute)
                .filter(NotePageAttribute.page_id == page_id)
                .order_by(NotePageAttribute.position)
                .all()
            )

            return NotePageWithBranch(
                **NotePageModel.model_validate(page).model_dump(),
                branch=NotePageBranchModel.model_validate(branch),
                content=NotePageContentModel.model_validate(content) if content else None,
                attributes=[NotePageAttributeModel.model_validate(a) for a in attributes],
            )

    def get_child_pages(
        self, parent_page_id: str, user_id: str
    ) -> List[NotePageWithBranch]:
        """Get child pages of a given page (pages where parent_id = this page)"""
        with get_db() as db:
            # First verify the parent page exists and user has access
            parent_page = db.query(NotePage).filter(NotePage.id == parent_page_id).first()
            if not parent_page:
                return []

            # Get first branch of parent to check access
            parent_branch = db.query(NotePageBranch).filter(
                NotePageBranch.page_id == parent_page_id
            ).first()
            if not parent_branch:
                return []

            section = db.query(NoteSection).filter(
                NoteSection.id == parent_branch.section_id
            ).first()
            if not section:
                return []

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "read"):
                return []

            # Get branches where parent_id = this page
            child_branches = (
                db.query(NotePageBranch)
                .filter(NotePageBranch.parent_id == parent_page_id)
                .order_by(NotePageBranch.position)
                .all()
            )

            results = []
            for branch in child_branches:
                page = db.query(NotePage).filter(
                    NotePage.id == branch.page_id,
                    NotePage.is_deleted == False,
                ).first()

                if page:
                    # Get content for preview
                    content = db.query(NotePageContent).filter(
                        NotePageContent.page_id == page.id
                    ).first()

                    results.append(NotePageWithBranch(
                        **NotePageModel.model_validate(page).model_dump(),
                        branch=NotePageBranchModel.model_validate(branch),
                        content=NotePageContentModel.model_validate(content) if content else None,
                    ))

            return results

    def update_page(
        self, page_id: str, user_id: str, form_data: NotePageUpdateForm
    ) -> Optional[NotePageModel]:
        """Update page metadata"""
        with get_db() as db:
            page = db.query(NotePage).filter(NotePage.id == page_id).first()
            if not page:
                return None

            # Check access via any branch
            branch = db.query(NotePageBranch).filter(NotePageBranch.page_id == page_id).first()
            if not branch:
                return None

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return None

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return None

            try:
                update_data = form_data.model_dump(exclude_unset=True)
                for key, value in update_data.items():
                    setattr(page, key, value)

                page.updated_at = int(time.time())
                db.commit()
                db.refresh(page)
                return NotePageModel.model_validate(page)
            except Exception as e:
                log.exception(f"Error updating page: {e}")
                db.rollback()
                return None

    def update_page_content(
        self, page_id: str, user_id: str, form_data: NotePageContentForm
    ) -> Optional[NotePageContentModel]:
        """Update page content"""
        with get_db() as db:
            page = db.query(NotePage).filter(NotePage.id == page_id).first()
            if not page:
                return None

            # Check access
            branch = db.query(NotePageBranch).filter(NotePageBranch.page_id == page_id).first()
            if not branch:
                return None

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return None

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return None

            # Get or create content
            content = db.query(NotePageContent).filter(
                NotePageContent.page_id == page_id
            ).first()

            now = int(time.time())

            if not content:
                content_id = str(uuid.uuid4())
                content = NotePageContent(
                    id=content_id,
                    page_id=page_id,
                    created_at=now,
                )
                db.add(content)

            try:
                # Create revision before updating
                self._create_revision(db, page, content, user_id)

                # Update content
                if form_data.content_html is not None:
                    content.content_html = form_data.content_html
                if form_data.content_json is not None:
                    content.content_json = form_data.content_json
                if form_data.content_md is not None:
                    content.content_md = form_data.content_md

                # Update search text
                content.search_text = self._extract_search_text(
                    content.content_html, content.content_md
                )

                # Update page timestamp
                page.updated_at = now

                db.commit()
                db.refresh(content)
                return NotePageContentModel.model_validate(content)
            except Exception as e:
                log.exception(f"Error updating page content: {e}")
                db.rollback()
                return None

    def clone_page(
        self, user_id: str, form_data: NotePageCloneForm
    ) -> Optional[NotePageBranchModel]:
        """Clone page to another location (creates new branch)"""
        with get_db() as db:
            # Check source page exists
            page = db.query(NotePage).filter(NotePage.id == form_data.page_id).first()
            if not page:
                return None

            # Check target section access
            section = db.query(NoteSection).filter(
                NoteSection.id == form_data.target_section_id
            ).first()
            if not section:
                return None

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return None

            # Check for duplicate (same page in same location)
            existing = (
                db.query(NotePageBranch)
                .filter(
                    NotePageBranch.page_id == form_data.page_id,
                    NotePageBranch.section_id == form_data.target_section_id,
                    NotePageBranch.parent_id == form_data.target_parent_id,
                )
                .first()
            )
            if existing:
                return NotePageBranchModel.model_validate(existing)

            branch_id = str(uuid.uuid4())
            now = int(time.time())

            branch = NotePageBranch(
                id=branch_id,
                page_id=form_data.page_id,
                section_id=form_data.target_section_id,
                parent_id=form_data.target_parent_id,
                prefix=form_data.prefix,
                position=0,
                is_expanded=True,
                created_at=now,
                updated_at=now,
            )

            try:
                db.add(branch)
                db.commit()
                db.refresh(branch)
                return NotePageBranchModel.model_validate(branch)
            except Exception as e:
                log.exception(f"Error cloning page: {e}")
                db.rollback()
                return None

    def move_page(
        self, user_id: str, form_data: NotePageMoveForm
    ) -> Optional[NotePageBranchModel]:
        """Move page to another location (updates branch)"""
        with get_db() as db:
            branch = db.query(NotePageBranch).filter(
                NotePageBranch.id == form_data.branch_id
            ).first()
            if not branch:
                return None

            # Check source section access
            source_section = db.query(NoteSection).filter(
                NoteSection.id == branch.section_id
            ).first()
            if not source_section:
                return None

            if not NoteNotebooks._can_access(db, source_section.notebook_id, user_id, "write"):
                return None

            # Check target section access
            target_section = db.query(NoteSection).filter(
                NoteSection.id == form_data.target_section_id
            ).first()
            if not target_section:
                return None

            if not NoteNotebooks._can_access(db, target_section.notebook_id, user_id, "write"):
                return None

            try:
                branch.section_id = form_data.target_section_id
                branch.parent_id = form_data.target_parent_id
                branch.position = form_data.position
                branch.updated_at = int(time.time())

                db.commit()
                db.refresh(branch)
                return NotePageBranchModel.model_validate(branch)
            except Exception as e:
                log.exception(f"Error moving page: {e}")
                db.rollback()
                return None

    def delete_page_branch(self, branch_id: str, user_id: str) -> bool:
        """Delete a branch (unlink from location). Deletes page if last branch."""
        with get_db() as db:
            branch = db.query(NotePageBranch).filter(NotePageBranch.id == branch_id).first()
            if not branch:
                return False

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return False

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return False

            page_id = branch.page_id

            try:
                db.query(NotePageBranch).filter(NotePageBranch.id == branch_id).delete()

                # Check if this was the last branch
                remaining = db.query(NotePageBranch).filter(
                    NotePageBranch.page_id == page_id
                ).count()

                if remaining == 0:
                    # Delete orphan page
                    db.query(NotePageContent).filter(
                        NotePageContent.page_id == page_id
                    ).delete(synchronize_session=False)
                    db.query(NotePageAttribute).filter(
                        NotePageAttribute.page_id == page_id
                    ).delete(synchronize_session=False)
                    db.query(NotePageRevision).filter(
                        NotePageRevision.page_id == page_id
                    ).delete(synchronize_session=False)
                    db.query(NotePage).filter(
                        NotePage.id == page_id
                    ).delete(synchronize_session=False)

                db.commit()
                return True
            except Exception as e:
                log.exception(f"Error deleting page branch: {e}")
                db.rollback()
                return False

    def search_pages(
        self, user_id: str, form_data: NoteSearchForm
    ) -> List[NoteSearchResult]:
        """Full-text search across accessible pages"""
        with get_db() as db:
            # Get user's accessible notebook IDs
            accessible_notebooks = NoteNotebooks.get_notebooks_by_user_id(user_id)
            notebook_ids = [n.id for n in accessible_notebooks]

            if form_data.notebook_ids:
                notebook_ids = [n for n in notebook_ids if n in form_data.notebook_ids]

            if not notebook_ids:
                return []

            # Get sections in accessible notebooks
            sections = (
                db.query(NoteSection)
                .filter(NoteSection.notebook_id.in_(notebook_ids))
                .all()
            )
            section_ids = [s.id for s in sections]
            section_map = {s.id: s for s in sections}

            # Get notebook map
            notebook_map = {n.id: n for n in accessible_notebooks}

            if not section_ids:
                return []

            # PostgreSQL full-text search
            # Using raw SQL for tsvector search
            from sqlalchemy import text

            sql = text("""
                SELECT
                    p.id as page_id,
                    p.title,
                    p.type,
                    p.mime,
                    p.is_protected,
                    p.is_deleted,
                    p.is_pinned,
                    p.created_by,
                    p.created_at,
                    p.updated_at,
                    b.section_id,
                    c.search_text,
                    ts_rank(c.search_vector, plainto_tsquery('english', :query)) as rank
                FROM note_page p
                JOIN note_page_branch b ON b.page_id = p.id
                JOIN note_page_content c ON c.page_id = p.id
                WHERE b.section_id = ANY(:section_ids)
                    AND p.is_deleted = false
                    AND c.search_vector @@ plainto_tsquery('english', :query)
                ORDER BY rank DESC
                LIMIT :limit
            """)

            try:
                results = db.execute(
                    sql,
                    {
                        "query": form_data.query,
                        "section_ids": section_ids,
                        "limit": form_data.limit,
                    },
                ).fetchall()

                search_results = []
                for row in results:
                    section = section_map.get(row.section_id)
                    notebook = notebook_map.get(section.notebook_id) if section else None

                    # Create snippet from search_text
                    snippet = self._create_snippet(row.search_text, form_data.query)

                    search_results.append(NoteSearchResult(
                        page=NotePageModel(
                            id=row.page_id,
                            title=row.title,
                            type=row.type,
                            mime=row.mime,
                            is_protected=row.is_protected,
                            is_deleted=row.is_deleted,
                            is_pinned=row.is_pinned,
                            created_by=row.created_by,
                            created_at=row.created_at,
                            updated_at=row.updated_at,
                        ),
                        notebook_title=notebook.title if notebook else "Unknown",
                        section_title=section.title if section else "Unknown",
                        snippet=snippet,
                        rank=float(row.rank),
                    ))

                return search_results
            except Exception as e:
                log.exception(f"Error searching pages: {e}")
                return []

    def get_page_revisions(
        self, page_id: str, user_id: str
    ) -> List[NotePageRevisionModel]:
        """Get revision history for a page"""
        with get_db() as db:
            # Check access
            branch = db.query(NotePageBranch).filter(NotePageBranch.page_id == page_id).first()
            if not branch:
                return []

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return []

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "read"):
                return []

            revisions = (
                db.query(NotePageRevision)
                .filter(NotePageRevision.page_id == page_id)
                .order_by(NotePageRevision.revision_num.desc())
                .all()
            )

            return [NotePageRevisionModel.model_validate(r) for r in revisions]

    def restore_revision(
        self, page_id: str, revision_id: str, user_id: str
    ) -> Optional[NotePageContentModel]:
        """Restore page content from a revision"""
        with get_db() as db:
            # Check access
            branch = db.query(NotePageBranch).filter(NotePageBranch.page_id == page_id).first()
            if not branch:
                return None

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return None

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return None

            revision = (
                db.query(NotePageRevision)
                .filter(
                    NotePageRevision.id == revision_id,
                    NotePageRevision.page_id == page_id,
                )
                .first()
            )
            if not revision:
                return None

            # Get current page and content
            page = db.query(NotePage).filter(NotePage.id == page_id).first()
            content = db.query(NotePageContent).filter(
                NotePageContent.page_id == page_id
            ).first()

            if not page or not content:
                return None

            try:
                # Create revision of current state
                self._create_revision(db, page, content, user_id)

                # Restore from revision
                page.title = revision.title
                content.content_html = revision.content_html
                content.content_json = revision.content_json
                content.search_text = self._extract_search_text(
                    revision.content_html, None
                )

                page.updated_at = int(time.time())

                db.commit()
                db.refresh(content)
                return NotePageContentModel.model_validate(content)
            except Exception as e:
                log.exception(f"Error restoring revision: {e}")
                db.rollback()
                return None

    def _create_revision(
        self, db: Session, page: NotePage, content: NotePageContent, user_id: str
    ) -> None:
        """Create a revision of the current page state"""
        # Get max revision number
        max_rev = (
            db.query(NotePageRevision.revision_num)
            .filter(NotePageRevision.page_id == page.id)
            .order_by(NotePageRevision.revision_num.desc())
            .first()
        )
        next_rev = (max_rev[0] + 1) if max_rev else 1

        revision = NotePageRevision(
            id=str(uuid.uuid4()),
            page_id=page.id,
            title=page.title,
            content_html=content.content_html if content else None,
            content_json=content.content_json if content else None,
            revision_num=next_rev,
            created_by=user_id,
            created_at=int(time.time()),
        )
        db.add(revision)

    def _extract_search_text(
        self, html: Optional[str], markdown: Optional[str]
    ) -> str:
        """Extract plain text for search indexing"""
        import re

        text = ""

        if html:
            # Remove HTML tags
            text = re.sub(r"<[^>]+>", " ", html)

        if markdown:
            # Add markdown content
            text += " " + markdown

        # Clean up whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def _create_snippet(self, text: str, query: str, max_length: int = 200) -> str:
        """Create a search result snippet with query highlighted"""
        if not text:
            return ""

        # Find query position
        query_lower = query.lower()
        text_lower = text.lower()
        pos = text_lower.find(query_lower)

        if pos == -1:
            # Query not found, return beginning
            return text[:max_length] + ("..." if len(text) > max_length else "")

        # Calculate snippet range
        start = max(0, pos - 50)
        end = min(len(text), pos + len(query) + 150)

        snippet = text[start:end]

        if start > 0:
            snippet = "..." + snippet
        if end < len(text):
            snippet = snippet + "..."

        return snippet


class NotePageAttributesTable:
    """Database operations for page attributes"""

    def create_attribute(
        self, user_id: str, form_data: NotePageAttributeForm
    ) -> Optional[NotePageAttributeModel]:
        """Create a new attribute"""
        with get_db() as db:
            # Check page access
            branch = db.query(NotePageBranch).filter(
                NotePageBranch.page_id == form_data.page_id
            ).first()
            if not branch:
                return None

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return None

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return None

            attribute_id = str(uuid.uuid4())
            now = int(time.time())

            attribute = NotePageAttribute(
                id=attribute_id,
                page_id=form_data.page_id,
                type=form_data.type,
                name=form_data.name,
                value=form_data.value,
                is_inheritable=form_data.is_inheritable,
                position=form_data.position,
                created_at=now,
                updated_at=now,
            )

            try:
                db.add(attribute)
                db.commit()
                db.refresh(attribute)
                return NotePageAttributeModel.model_validate(attribute)
            except Exception as e:
                log.exception(f"Error creating attribute: {e}")
                db.rollback()
                return None

    def get_attributes_by_page_id(
        self, page_id: str, user_id: str
    ) -> List[NotePageAttributeModel]:
        """Get all attributes for a page"""
        with get_db() as db:
            # Check access
            branch = db.query(NotePageBranch).filter(NotePageBranch.page_id == page_id).first()
            if not branch:
                return []

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return []

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "read"):
                return []

            attributes = (
                db.query(NotePageAttribute)
                .filter(NotePageAttribute.page_id == page_id)
                .order_by(NotePageAttribute.position)
                .all()
            )

            return [NotePageAttributeModel.model_validate(a) for a in attributes]

    def delete_attribute(self, attribute_id: str, user_id: str) -> bool:
        """Delete an attribute"""
        with get_db() as db:
            attribute = db.query(NotePageAttribute).filter(
                NotePageAttribute.id == attribute_id
            ).first()
            if not attribute:
                return False

            # Check access
            branch = db.query(NotePageBranch).filter(
                NotePageBranch.page_id == attribute.page_id
            ).first()
            if not branch:
                return False

            section = db.query(NoteSection).filter(NoteSection.id == branch.section_id).first()
            if not section:
                return False

            if not NoteNotebooks._can_access(db, section.notebook_id, user_id, "write"):
                return False

            try:
                db.query(NotePageAttribute).filter(
                    NotePageAttribute.id == attribute_id
                ).delete()
                db.commit()
                return True
            except Exception as e:
                log.exception(f"Error deleting attribute: {e}")
                db.rollback()
                return False


class NoteUserStateTable:
    """Database operations for user state (open tabs, etc.)"""

    def get_user_state(self, user_id: str) -> Optional[NoteUserStateModel]:
        """Get user's state (open tabs, preferences)"""
        with get_db() as db:
            state = db.query(NoteUserState).filter(
                NoteUserState.user_id == user_id
            ).first()

            if not state:
                return None

            # Parse open_tabs JSON
            open_tabs = []
            if state.open_tabs:
                try:
                    tabs_data = json.loads(state.open_tabs)
                    open_tabs = [NoteOpenTab(**tab) for tab in tabs_data]
                except (json.JSONDecodeError, TypeError):
                    open_tabs = []

            return NoteUserStateModel(
                id=state.id,
                user_id=state.user_id,
                open_tabs=open_tabs,
                active_tab_id=state.active_tab_id,
                sidebar_collapsed=state.sidebar_collapsed or False,
                last_notebook_id=state.last_notebook_id,
                last_section_id=state.last_section_id,
                created_at=state.created_at,
                updated_at=state.updated_at,
            )

    def update_user_state(
        self, user_id: str, form_data: NoteUserStateUpdateForm
    ) -> Optional[NoteUserStateModel]:
        """Update (or create) user's state"""
        with get_db() as db:
            state = db.query(NoteUserState).filter(
                NoteUserState.user_id == user_id
            ).first()

            now = int(time.time())

            if not state:
                # Create new state
                state = NoteUserState(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    created_at=now,
                    updated_at=now,
                )
                db.add(state)

            # Update fields if provided
            if form_data.open_tabs is not None:
                tabs_json = json.dumps([tab.model_dump() for tab in form_data.open_tabs])
                state.open_tabs = tabs_json

            if form_data.active_tab_id is not None:
                state.active_tab_id = form_data.active_tab_id

            if form_data.sidebar_collapsed is not None:
                state.sidebar_collapsed = form_data.sidebar_collapsed

            if form_data.last_notebook_id is not None:
                state.last_notebook_id = form_data.last_notebook_id

            if form_data.last_section_id is not None:
                state.last_section_id = form_data.last_section_id

            state.updated_at = now

            try:
                db.commit()
                return self.get_user_state(user_id)
            except Exception as e:
                log.exception(f"Error updating user state: {e}")
                db.rollback()
                return None

    def clear_user_state(self, user_id: str) -> bool:
        """Clear user's state (reset all)"""
        with get_db() as db:
            try:
                db.query(NoteUserState).filter(
                    NoteUserState.user_id == user_id
                ).delete()
                db.commit()
                return True
            except Exception as e:
                log.exception(f"Error clearing user state: {e}")
                db.rollback()
                return False


####################
# Singleton Instances
####################

NoteNotebooks = NoteNotebooksTable()
NoteSections = NoteSectionsTable()
NotePages = NotePagesTable()
NotePageAttributes = NotePageAttributesTable()
NoteUserStates = NoteUserStateTable()
