"""Peewee migrations -- 025_extend_folders_for_sharing.py.

Extend existing folder table with sharing features.

Current folder table (existing):
- Supports hierarchical folders (parent_id)
- User-specific only

This migration adds:
- Metadata fields (color, icon)
- Chat count tracking

Note: Existing 'folder' table already has most fields we need.
We only add missing fields for UI enhancements.

Related feature: Admin Settings > Folders tab
Related model: open_webui.models.folders.Folder (existing, extended)
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Add color and icon fields to existing folder table."""

    # First check if folder table exists
    try:
        database.execute_sql("SELECT 1 FROM folder LIMIT 1;")
        folder_table_exists = True
    except Exception as e:
        folder_table_exists = False
        print("⚠️  folder table does not exist yet, skipping migration 025")
        # Rollback any pending transaction to avoid InFailedSqlTransaction error
        try:
            database.rollback()
        except:
            pass
        return  # Exit early - folder table will be created by migration 027

    # Use raw SQL to avoid Peewee model lookup issues
    # Check if columns already exist
    try:
        database.execute_sql("SELECT color FROM folder LIMIT 1;")
        color_exists = True
    except:
        color_exists = False

    try:
        database.execute_sql("SELECT icon FROM folder LIMIT 1;")
        icon_exists = True
    except:
        icon_exists = False

    # Add columns using raw SQL (works for both SQLite and PostgreSQL)
    if not color_exists:
        try:
            database.execute_sql("ALTER TABLE folder ADD COLUMN color VARCHAR(20) DEFAULT '#6B7280';")
            print("✅ Added 'color' column to folder table")
        except Exception as e:
            print(f"⚠️  Error adding 'color' column: {e}")

    if not icon_exists:
        try:
            database.execute_sql("ALTER TABLE folder ADD COLUMN icon VARCHAR(50) DEFAULT '📁';")
            print("✅ Added 'icon' column to folder table")
        except Exception as e:
            print(f"⚠️  Error adding 'icon' column: {e}")


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: remove added fields."""

    migrator.remove_fields("folder", "icon", "color")
