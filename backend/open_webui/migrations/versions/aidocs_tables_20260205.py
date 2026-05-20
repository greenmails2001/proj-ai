"""Create AI-Docs tables

Revision ID: aidocs_20260205
Revises: None (standalone migration)
Create Date: 2026-02-05

Tables:
- aidocs_folder: Document folders/categories with hierarchy
- aidocs_file: Individual files with metadata and preview methods
- aidocs_access: Permission assignments (group/user → folder/file)
- aidocs_audit_log: Access audit trail
"""

from alembic import op
import sqlalchemy as sa

revision = "aidocs_20260205"
down_revision = None  # Standalone migration - run manually
branch_labels = None
depends_on = None


def upgrade():
    # Create aidocs_folder table
    print("Creating aidocs_folder table...")
    op.create_table(
        "aidocs_folder",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("code", sa.String(100), nullable=False, unique=True),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("name_vi", sa.String(300), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("description_vi", sa.Text(), nullable=True),
        sa.Column("icon", sa.String(50), nullable=True, default="📁"),
        sa.Column("root_path", sa.String(500), nullable=False),
        sa.Column("parent_id", sa.String(100), sa.ForeignKey("aidocs_folder.id"), nullable=True),
        sa.Column("level", sa.Integer(), nullable=False, default=1),
        sa.Column("sort_order", sa.Integer(), nullable=False, default=0),
        sa.Column("is_session_folder", sa.Boolean(), nullable=False, default=False),
        sa.Column("is_public", sa.Boolean(), nullable=False, default=True),
        sa.Column("file_count", sa.Integer(), nullable=False, default=0),
        sa.Column("total_size", sa.BigInteger(), nullable=False, default=0),
        sa.Column("meta", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_aidocs_folder_parent", "aidocs_folder", ["parent_id"])
    op.create_index("idx_aidocs_folder_code", "aidocs_folder", ["code"])
    op.create_index("idx_aidocs_folder_root_path", "aidocs_folder", ["root_path"])

    # Create aidocs_file table
    print("Creating aidocs_file table...")
    op.create_table(
        "aidocs_file",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("folder_id", sa.String(100), sa.ForeignKey("aidocs_folder.id"), nullable=False),
        sa.Column("filename", sa.String(300), nullable=False),
        sa.Column("title", sa.String(300), nullable=True),
        sa.Column("title_vi", sa.String(300), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("file_type", sa.String(20), nullable=False, default="other"),
        sa.Column("file_extension", sa.String(20), nullable=True),
        sa.Column("mime_type", sa.String(100), nullable=True),
        sa.Column("preview_method", sa.String(50), nullable=False, default="download_only"),
        sa.Column("file_size", sa.BigInteger(), nullable=False, default=0),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, default=1),
        sa.Column("view_count", sa.Integer(), nullable=False, default=0),
        sa.Column("download_count", sa.Integer(), nullable=False, default=0),
        sa.Column("is_public", sa.Boolean(), nullable=False, default=True),
        sa.Column("meta", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_aidocs_file_folder", "aidocs_file", ["folder_id"])
    op.create_index("idx_aidocs_file_path", "aidocs_file", ["file_path"])
    op.create_index("idx_aidocs_file_type", "aidocs_file", ["file_type"])

    # Create aidocs_access table
    print("Creating aidocs_access table...")
    op.create_table(
        "aidocs_access",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("resource_type", sa.String(20), nullable=False),  # folder/file
        sa.Column("resource_id", sa.String(100), nullable=False),
        sa.Column("target_type", sa.String(20), nullable=False),  # group/user
        sa.Column("target_id", sa.String(100), nullable=False),
        sa.Column("access_level", sa.String(20), nullable=False, default="view"),  # view/download/manage
        sa.Column("granted_by", sa.String(100), nullable=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("meta", sa.JSON(), nullable=True),
    )
    op.create_index("idx_aidocs_access_resource", "aidocs_access", ["resource_type", "resource_id"])
    op.create_index("idx_aidocs_access_target", "aidocs_access", ["target_type", "target_id"])

    # Create aidocs_audit_log table
    print("Creating aidocs_audit_log table...")
    op.create_table(
        "aidocs_audit_log",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("event_type", sa.String(50), nullable=False),  # file_view, file_download, folder_access, etc.
        sa.Column("resource_type", sa.String(20), nullable=False),  # folder/file
        sa.Column("resource_id", sa.String(100), nullable=False),
        sa.Column("resource_name", sa.String(300), nullable=True),
        sa.Column("actor_id", sa.String(100), nullable=False),
        sa.Column("actor_name", sa.String(200), nullable=True),
        sa.Column("actor_ip", sa.String(50), nullable=True),
        sa.Column("user_agent", sa.String(500), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_aidocs_audit_event", "aidocs_audit_log", ["event_type"])
    op.create_index("idx_aidocs_audit_resource", "aidocs_audit_log", ["resource_type", "resource_id"])
    op.create_index("idx_aidocs_audit_actor", "aidocs_audit_log", ["actor_id"])
    op.create_index("idx_aidocs_audit_created", "aidocs_audit_log", ["created_at"])

    print("AI-Docs tables created successfully!")


def downgrade():
    op.drop_table("aidocs_audit_log")
    op.drop_table("aidocs_access")
    op.drop_table("aidocs_file")
    op.drop_table("aidocs_folder")
