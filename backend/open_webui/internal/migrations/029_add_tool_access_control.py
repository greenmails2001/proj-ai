"""Peewee migrations -- 029_add_tool_access_control.py.

Add access_control column to tool table.

SQLite has this column but PostgreSQL migration doesn't.
"""

import peewee as pw
from peewee_migrate import Migrator


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Add access_control column to tool table."""

    try:
        database.execute_sql("ALTER TABLE tool ADD COLUMN IF NOT EXISTS access_control JSONB;")
        print("✅ Added 'access_control' to 'tool' table")
    except Exception as e:
        print(f"⚠️  Error adding 'access_control' to 'tool': {e}")


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: remove access_control column."""

    try:
        database.execute_sql("ALTER TABLE tool DROP COLUMN IF EXISTS access_control;")
    except Exception as e:
        print(f"Error during rollback: {e}")
