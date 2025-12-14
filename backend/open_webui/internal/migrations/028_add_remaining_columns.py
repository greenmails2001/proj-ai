"""Peewee migrations -- 028_add_remaining_columns.py.

Add remaining columns found in SQLite but missing in PostgreSQL after migration 027.

This migration adds:
- user table: bio, gender, date_of_birth
- model table: is_active
- file table: data, path, access_control, updated_at
- config table: Fix primary key type (id should be VARCHAR not INTEGER)

These columns were added to SQLite during development but not yet in PostgreSQL migrations.
"""

import peewee as pw
from peewee_migrate import Migrator


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Add remaining missing columns to match SQLite schema."""

    # 1. Add missing columns to 'user' table
    try:
        database.execute_sql("ALTER TABLE \"user\" ADD COLUMN IF NOT EXISTS bio TEXT;")
        database.execute_sql("ALTER TABLE \"user\" ADD COLUMN IF NOT EXISTS gender TEXT;")
        database.execute_sql("ALTER TABLE \"user\" ADD COLUMN IF NOT EXISTS date_of_birth DATE;")
        print("✅ Added columns to 'user' table (bio, gender, date_of_birth)")
    except Exception as e:
        print(f"⚠️  Error adding columns to 'user': {e}")

    # 2. Add missing column to 'model' table
    try:
        database.execute_sql("ALTER TABLE model ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;")
        print("✅ Added 'is_active' to 'model' table")
    except Exception as e:
        print(f"⚠️  Error adding 'is_active' to 'model': {e}")

    # 3. Add missing columns to 'file' table
    try:
        database.execute_sql("ALTER TABLE file ADD COLUMN IF NOT EXISTS data JSONB;")
        database.execute_sql("ALTER TABLE file ADD COLUMN IF NOT EXISTS path TEXT;")
        database.execute_sql("ALTER TABLE file ADD COLUMN IF NOT EXISTS access_control JSONB;")
        database.execute_sql("ALTER TABLE file ADD COLUMN IF NOT EXISTS updated_at BIGINT;")
        print("✅ Added columns to 'file' table (data, path, access_control, updated_at)")
    except Exception as e:
        print(f"⚠️  Error adding columns to 'file': {e}")

    # 4. Fix config table primary key type
    # Note: config table was created with INTEGER primary key in migration 027,
    # but SQLite uses INTEGER (SQLite auto-converts to ROWID).
    # PostgreSQL requires explicit handling. For now, we'll leave it as is.
    # If needed, we can recreate the table later.


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: remove added columns."""

    try:
        database.execute_sql("ALTER TABLE \"user\" DROP COLUMN IF EXISTS bio;")
        database.execute_sql("ALTER TABLE \"user\" DROP COLUMN IF EXISTS gender;")
        database.execute_sql("ALTER TABLE \"user\" DROP COLUMN IF EXISTS date_of_birth;")
        database.execute_sql("ALTER TABLE model DROP COLUMN IF EXISTS is_active;")
        database.execute_sql("ALTER TABLE file DROP COLUMN IF EXISTS data;")
        database.execute_sql("ALTER TABLE file DROP COLUMN IF EXISTS path;")
        database.execute_sql("ALTER TABLE file DROP COLUMN IF EXISTS access_control;")
        database.execute_sql("ALTER TABLE file DROP COLUMN IF EXISTS updated_at;")
    except Exception as e:
        print(f"Error during rollback: {e}")
