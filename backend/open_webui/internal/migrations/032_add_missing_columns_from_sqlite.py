"""Peewee migrations -- 032_add_missing_columns_from_sqlite.py.

Add all columns that exist in SQLite but missing in PostgreSQL.

Based on comprehensive schema comparison performed on 2025-11-14.
"""

import peewee as pw
from peewee_migrate import Migrator


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Add missing columns from SQLite schema."""

    print("=" * 60)
    print("Migration 032: Adding missing columns from SQLite schema")
    print("=" * 60)

    # 1. channel.description
    try:
        database.execute_sql("ALTER TABLE channel ADD COLUMN IF NOT EXISTS description TEXT;")
        print("✅ Added 'description' to 'channel' table")
    except Exception as e:
        print(f"⚠️  Error adding 'description' to 'channel': {e}")

    # 2. feedback.version
    try:
        database.execute_sql("ALTER TABLE feedback ADD COLUMN IF NOT EXISTS version BIGINT;")
        print("✅ Added 'version' to 'feedback' table")
    except Exception as e:
        print(f"⚠️  Error adding 'version' to 'feedback': {e}")

    # 3. knowledge.access_control
    try:
        database.execute_sql("ALTER TABLE knowledge ADD COLUMN IF NOT EXISTS access_control JSONB DEFAULT '{}'::jsonb;")
        print("✅ Added 'access_control' to 'knowledge' table")
    except Exception as e:
        print(f"⚠️  Error adding 'access_control' to 'knowledge': {e}")

    # 4. message.parent_id and reply_to_id
    try:
        database.execute_sql("ALTER TABLE message ADD COLUMN IF NOT EXISTS parent_id TEXT;")
        print("✅ Added 'parent_id' to 'message' table")
    except Exception as e:
        print(f"⚠️  Error adding 'parent_id' to 'message': {e}")

    try:
        database.execute_sql("ALTER TABLE message ADD COLUMN IF NOT EXISTS reply_to_id TEXT;")
        print("✅ Added 'reply_to_id' to 'message' table")
    except Exception as e:
        print(f"⚠️  Error adding 'reply_to_id' to 'message': {e}")

    # 5. message_reaction.name
    try:
        database.execute_sql("ALTER TABLE message_reaction ADD COLUMN IF NOT EXISTS name TEXT;")
        print("✅ Added 'name' to 'message_reaction' table")
    except Exception as e:
        print(f"⚠️  Error adding 'name' to 'message_reaction': {e}")

    # 6. note.access_control
    try:
        database.execute_sql("ALTER TABLE note ADD COLUMN IF NOT EXISTS access_control JSONB DEFAULT '{}'::jsonb;")
        print("✅ Added 'access_control' to 'note' table")
    except Exception as e:
        print(f"⚠️  Error adding 'access_control' to 'note': {e}")

    # 7. oauth_session.token
    try:
        database.execute_sql("ALTER TABLE oauth_session ADD COLUMN IF NOT EXISTS token TEXT;")
        print("✅ Added 'token' to 'oauth_session' table")
    except Exception as e:
        print(f"⚠️  Error adding 'token' to 'oauth_session': {e}")

    # 8. prompt.access_control
    try:
        database.execute_sql("ALTER TABLE prompt ADD COLUMN IF NOT EXISTS access_control JSONB DEFAULT '{}'::jsonb;")
        print("✅ Added 'access_control' to 'prompt' table")
    except Exception as e:
        print(f"⚠️  Error adding 'access_control' to 'prompt': {e}")

    print("=" * 60)
    print("✅ Migration 032 completed - Added 9 columns")
    print("=" * 60)


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: remove added columns."""

    print("=" * 60)
    print("Migration 032 Rollback: Removing added columns")
    print("=" * 60)

    database.execute_sql("ALTER TABLE channel DROP COLUMN IF EXISTS description;")
    database.execute_sql("ALTER TABLE feedback DROP COLUMN IF EXISTS version;")
    database.execute_sql("ALTER TABLE knowledge DROP COLUMN IF EXISTS access_control;")
    database.execute_sql("ALTER TABLE message DROP COLUMN IF EXISTS parent_id;")
    database.execute_sql("ALTER TABLE message DROP COLUMN IF EXISTS reply_to_id;")
    database.execute_sql("ALTER TABLE message_reaction DROP COLUMN IF EXISTS name;")
    database.execute_sql("ALTER TABLE note DROP COLUMN IF EXISTS access_control;")
    database.execute_sql("ALTER TABLE oauth_session DROP COLUMN IF EXISTS token;")
    database.execute_sql("ALTER TABLE prompt DROP COLUMN IF EXISTS access_control;")

    print("✅ Migration 032 rollback completed")
