"""Peewee migrations -- 031_add_channel_type.py.

Add type column to channel table.

SQLite has this column but PostgreSQL migration 027 didn't include it.
"""

import peewee as pw
from peewee_migrate import Migrator


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Add type column to channel table."""

    try:
        database.execute_sql("ALTER TABLE channel ADD COLUMN IF NOT EXISTS type TEXT;")
        print("✅ Added 'type' to 'channel' table")
    except Exception as e:
        print(f"⚠️  Error adding 'type' to 'channel': {e}")


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: remove type column."""

    try:
        database.execute_sql("ALTER TABLE channel DROP COLUMN IF EXISTS type;")
    except Exception as e:
        print(f"Error during rollback: {e}")
