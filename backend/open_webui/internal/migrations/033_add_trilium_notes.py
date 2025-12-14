"""Peewee migrations -- 033_add_trilium_notes.py.

Add Trilium-style notes system with hierarchical tree structure,
cloning support, attributes, and multi-user sharing.

Schema designed to mirror TriliumNext architecture (all tables prefixed with note_):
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

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Create Trilium-style notes tables with note_* prefix."""

    # 1. NOTE_NOTEBOOK - Top-level container (like OneNote Notebook)
    @migrator.create_model
    class NoteNotebook(pw.Model):
        id = pw.CharField(max_length=36, primary_key=True)  # UUID
        user_id = pw.CharField(max_length=255, index=True)  # Owner

        title = pw.CharField(max_length=255)
        description = pw.TextField(null=True)
        icon = pw.CharField(max_length=50, null=True)  # Emoji or icon class
        color = pw.CharField(max_length=20, null=True)  # Hex color
        position = pw.IntegerField(default=0)  # Sort order

        is_deleted = pw.BooleanField(default=False)
        is_pinned = pw.BooleanField(default=False)

        meta = pw.TextField(null=True)  # JSON metadata

        created_at = pw.BigIntegerField()
        updated_at = pw.BigIntegerField()

        class Meta:
            table_name = "note_notebook"

    # 2. NOTE_SECTION - Tab within notebook (like OneNote Section)
    @migrator.create_model
    class NoteSection(pw.Model):
        id = pw.CharField(max_length=36, primary_key=True)  # UUID
        notebook_id = pw.CharField(max_length=36, index=True)  # FK to note_notebook

        title = pw.CharField(max_length=255)
        color = pw.CharField(max_length=20, null=True)  # Tab color
        icon = pw.CharField(max_length=50, null=True)
        position = pw.IntegerField(default=0)  # Tab order

        is_deleted = pw.BooleanField(default=False)

        created_at = pw.BigIntegerField()
        updated_at = pw.BigIntegerField()

        class Meta:
            table_name = "note_section"

    # 3. NOTE_PAGE - Individual note (content stored separately)
    @migrator.create_model
    class NotePage(pw.Model):
        id = pw.CharField(max_length=36, primary_key=True)  # UUID

        title = pw.CharField(max_length=500)
        type = pw.CharField(max_length=50, default='text')  # text, code, canvas, mindmap, relation-map
        mime = pw.CharField(max_length=100, default='text/html')

        is_protected = pw.BooleanField(default=False)  # Encrypted
        is_deleted = pw.BooleanField(default=False)
        is_pinned = pw.BooleanField(default=False)

        # Denormalized for quick access (actual owner via notebook)
        created_by = pw.CharField(max_length=255, null=True)

        created_at = pw.BigIntegerField()
        updated_at = pw.BigIntegerField()

        class Meta:
            table_name = "note_page"

    # 4. NOTE_PAGE_BRANCH - Enables cloning (same page, multiple locations)
    @migrator.create_model
    class NotePageBranch(pw.Model):
        id = pw.CharField(max_length=36, primary_key=True)  # UUID

        page_id = pw.CharField(max_length=36, index=True)  # FK to note_page
        section_id = pw.CharField(max_length=36, index=True)  # FK to note_section
        parent_id = pw.CharField(max_length=36, null=True, index=True)  # NULL=root, or page_id for nesting

        prefix = pw.CharField(max_length=100, null=True)  # Location-specific display prefix
        position = pw.IntegerField(default=0)  # Sort order among siblings
        is_expanded = pw.BooleanField(default=True)  # Tree state

        created_at = pw.BigIntegerField()
        updated_at = pw.BigIntegerField()

        class Meta:
            table_name = "note_page_branch"
            indexes = (
                # Prevent duplicate clones in same location
                (('page_id', 'section_id', 'parent_id'), True),
            )

    # 5. NOTE_PAGE_CONTENT - Separate content for lazy-loading
    @migrator.create_model
    class NotePageContent(pw.Model):
        id = pw.CharField(max_length=36, primary_key=True)  # UUID
        page_id = pw.CharField(max_length=36, index=True)  # FK to note_page

        content_html = pw.TextField(null=True)  # Rendered HTML
        content_json = pw.TextField(null=True)  # TipTap/ProseMirror JSON
        content_md = pw.TextField(null=True)  # Markdown source

        # Full-text search (PostgreSQL tsvector will be added via raw SQL)
        search_text = pw.TextField(null=True)  # Plain text for search

        created_at = pw.BigIntegerField()

        class Meta:
            table_name = "note_page_content"

    # 6. NOTE_PAGE_ATTRIBUTE - Labels and Relations (like Trilium)
    @migrator.create_model
    class NotePageAttribute(pw.Model):
        id = pw.CharField(max_length=36, primary_key=True)  # UUID
        page_id = pw.CharField(max_length=36, index=True)  # FK to note_page

        type = pw.CharField(max_length=20)  # 'label' or 'relation'
        name = pw.CharField(max_length=255, index=True)  # Attribute key
        value = pw.TextField(null=True)  # For label: value, for relation: target page_id

        is_inheritable = pw.BooleanField(default=False)  # Inherit to children
        position = pw.IntegerField(default=0)

        created_at = pw.BigIntegerField()
        updated_at = pw.BigIntegerField()

        class Meta:
            table_name = "note_page_attribute"
            indexes = (
                (('page_id', 'type', 'name'), False),
            )

    # 7. NOTE_PAGE_REVISION - Version history
    @migrator.create_model
    class NotePageRevision(pw.Model):
        id = pw.CharField(max_length=36, primary_key=True)  # UUID
        page_id = pw.CharField(max_length=36, index=True)  # FK to note_page

        title = pw.CharField(max_length=500)
        content_html = pw.TextField(null=True)
        content_json = pw.TextField(null=True)

        revision_num = pw.IntegerField(default=1)
        created_by = pw.CharField(max_length=255, null=True)

        created_at = pw.BigIntegerField()

        class Meta:
            table_name = "note_page_revision"

    # 8. NOTE_NOTEBOOK_SHARE - Multi-user access control
    @migrator.create_model
    class NoteNotebookShare(pw.Model):
        id = pw.CharField(max_length=36, primary_key=True)  # UUID
        notebook_id = pw.CharField(max_length=36, index=True)  # FK to note_notebook
        user_id = pw.CharField(max_length=255, index=True)  # Shared with user

        permission = pw.CharField(max_length=20, default='read')  # read, write, admin

        shared_by = pw.CharField(max_length=255, null=True)  # Who shared
        created_at = pw.BigIntegerField()

        class Meta:
            table_name = "note_notebook_share"
            indexes = (
                (('notebook_id', 'user_id'), True),  # Unique per user per notebook
            )

    # NOTE: PostgreSQL full-text search will be added in migration 034
    # because peewee_migrate creates tables AFTER the migrate() function completes.
    # The @migrator.create_model decorators queue table creation operations.
    pass


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: drop all Trilium-style notes tables."""

    # Drop in reverse order (due to foreign key constraints)
    migrator.remove_model("note_notebook_share")
    migrator.remove_model("note_page_revision")
    migrator.remove_model("note_page_attribute")
    migrator.remove_model("note_page_content")
    migrator.remove_model("note_page_branch")
    migrator.remove_model("note_page")
    migrator.remove_model("note_section")
    migrator.remove_model("note_notebook")

    # NOTE: PostgreSQL full-text search objects are handled by migration 034
