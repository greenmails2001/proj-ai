"""Peewee migrations -- 030_add_group_permissions.py.

Add permissions column to group table.

SQLite has this column but PostgreSQL migration 027 didn't include it.
"""

import peewee as pw
from peewee_migrate import Migrator


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Add permissions column to group table."""

    try:
        database.execute_sql("ALTER TABLE \"group\" ADD COLUMN IF NOT EXISTS permissions JSONB DEFAULT '{}'::jsonb;")
        print("✅ Added 'permissions' to 'group' table")
    except Exception as e:
        print(f"⚠️  Error adding 'permissions' to 'group': {e}")


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: remove permissions column."""

    try:
        database.execute_sql("ALTER TABLE \"group\" DROP COLUMN IF EXISTS permissions;")
    except Exception as e:
        print(f"Error during rollback: {e}")
