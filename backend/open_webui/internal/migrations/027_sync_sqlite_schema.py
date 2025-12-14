"""Peewee migrations -- 027_sync_sqlite_schema.py.

Sync PostgreSQL schema with SQLite to support data migration.

SQLite database has newer columns from development that need to be
added to PostgreSQL before data migration.

This migration adds missing columns found in SQLite but not in PostgreSQL.
"""

import peewee as pw
from peewee_migrate import Migrator


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Add missing columns to match SQLite schema."""

    # 1. Add missing columns to 'chat' table
    try:
        database.execute_sql("ALTER TABLE chat ADD COLUMN IF NOT EXISTS pinned BOOLEAN DEFAULT FALSE;")
        database.execute_sql("ALTER TABLE chat ADD COLUMN IF NOT EXISTS meta JSONB DEFAULT '{}'::jsonb;")
        database.execute_sql("ALTER TABLE chat ADD COLUMN IF NOT EXISTS folder_id TEXT;")
        print("✅ Added columns to 'chat' table")
    except Exception as e:
        print(f"⚠️  Error adding columns to 'chat': {e}")

    # 2. Add missing columns to 'user' table
    try:
        database.execute_sql("ALTER TABLE \"user\" ADD COLUMN IF NOT EXISTS username VARCHAR(255);")
        print("✅ Added 'username' to 'user' table")
    except Exception as e:
        print(f"⚠️  Error adding 'username' to 'user': {e}")

    # 3. Add missing columns to 'model' table
    try:
        database.execute_sql("ALTER TABLE model ADD COLUMN IF NOT EXISTS access_control JSONB DEFAULT '{}'::jsonb;")
        print("✅ Added 'access_control' to 'model' table")
    except Exception as e:
        print(f"⚠️  Error adding 'access_control' to 'model': {e}")

    # 4. Add missing columns to 'tag' table
    try:
        database.execute_sql("ALTER TABLE tag ADD COLUMN IF NOT EXISTS meta JSONB DEFAULT '{}'::jsonb;")
        print("✅ Added 'meta' to 'tag' table")
    except Exception as e:
        print(f"⚠️  Error adding 'meta' to 'tag': {e}")

    # 5. Add missing columns to 'file' table
    try:
        database.execute_sql("ALTER TABLE file ADD COLUMN IF NOT EXISTS hash VARCHAR(255);")
        print("✅ Added 'hash' to 'file' table")
    except Exception as e:
        print(f"⚠️  Error adding 'hash' to 'file': {e}")

    # 6. Create missing tables (if they don't exist)
    missing_tables = [
        ("config", """
            CREATE TABLE IF NOT EXISTS config (
                id VARCHAR(255) PRIMARY KEY,
                data JSONB NOT NULL DEFAULT '{}'::jsonb,
                version INTEGER DEFAULT 0,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("knowledge", """
            CREATE TABLE IF NOT EXISTS knowledge (
                id VARCHAR(255) PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                data JSONB DEFAULT '{}'::jsonb,
                meta JSONB DEFAULT '{}'::jsonb,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("folder", """
            CREATE TABLE IF NOT EXISTS folder (
                id VARCHAR(255) NOT NULL,
                parent_id VARCHAR(255),
                user_id VARCHAR(255) NOT NULL,
                name VARCHAR(255) NOT NULL,
                items JSONB,
                meta JSONB,
                is_expanded BOOLEAN DEFAULT FALSE,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL,
                data JSONB,
                color VARCHAR(20) DEFAULT '#6B7280',
                icon VARCHAR(50) DEFAULT '📁',
                PRIMARY KEY (id, user_id)
            );
        """),
        ("group", """
            CREATE TABLE IF NOT EXISTS \"group\" (
                id VARCHAR(255) PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                data JSONB DEFAULT '{}'::jsonb,
                meta JSONB DEFAULT '{}'::jsonb,
                user_ids JSONB DEFAULT '[]'::jsonb,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("feedback", """
            CREATE TABLE IF NOT EXISTS feedback (
                id VARCHAR(255) PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                type VARCHAR(50),
                data JSONB DEFAULT '{}'::jsonb,
                meta JSONB DEFAULT '{}'::jsonb,
                snapshot JSONB,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("channel", """
            CREATE TABLE IF NOT EXISTS channel (
                id VARCHAR(255) PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                name VARCHAR(255) NOT NULL,
                data JSONB DEFAULT '{}'::jsonb,
                meta JSONB DEFAULT '{}'::jsonb,
                access_control JSONB DEFAULT '{}'::jsonb,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("channel_member", """
            CREATE TABLE IF NOT EXISTS channel_member (
                id VARCHAR(255) PRIMARY KEY,
                channel_id VARCHAR(255) NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                data JSONB DEFAULT '{}'::jsonb,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("message", """
            CREATE TABLE IF NOT EXISTS message (
                id VARCHAR(255) PRIMARY KEY,
                channel_id VARCHAR(255) NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                content TEXT,
                data JSONB DEFAULT '{}'::jsonb,
                meta JSONB DEFAULT '{}'::jsonb,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("message_reaction", """
            CREATE TABLE IF NOT EXISTS message_reaction (
                id VARCHAR(255) PRIMARY KEY,
                message_id VARCHAR(255) NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                emoji VARCHAR(50),
                created_at BIGINT NOT NULL
            );
        """),
        ("note", """
            CREATE TABLE IF NOT EXISTS note (
                id VARCHAR(255) PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                title VARCHAR(255),
                content TEXT,
                data JSONB DEFAULT '{}'::jsonb,
                meta JSONB DEFAULT '{}'::jsonb,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("oauth_session", """
            CREATE TABLE IF NOT EXISTS oauth_session (
                id VARCHAR(255) PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                provider VARCHAR(100),
                access_token TEXT,
                refresh_token TEXT,
                expires_at BIGINT,
                data JSONB DEFAULT '{}'::jsonb,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL
            );
        """),
        ("folder_chat", """
            CREATE TABLE IF NOT EXISTS folder_chat (
                folder_id VARCHAR(255) NOT NULL,
                chat_id VARCHAR(255) NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                created_at BIGINT NOT NULL,
                PRIMARY KEY (folder_id, chat_id)
            );
        """),
        ("folder_user_permission", """
            CREATE TABLE IF NOT EXISTS folder_user_permission (
                folder_id VARCHAR(255) NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                permission VARCHAR(50) NOT NULL,
                granted_at BIGINT NOT NULL,
                PRIMARY KEY (folder_id, user_id)
            );
        """),
    ]

    for table_name, create_sql in missing_tables:
        try:
            database.execute_sql(create_sql)
            print(f"✅ Created table '{table_name}'")
        except Exception as e:
            print(f"⚠️  Error creating table '{table_name}': {e}")

    # 7. Create indexes for chat table (from SQLite schema)
    try:
        database.execute_sql("CREATE INDEX IF NOT EXISTS folder_id_idx ON chat (folder_id);")
        database.execute_sql("CREATE INDEX IF NOT EXISTS user_id_pinned_idx ON chat (user_id, pinned);")
        database.execute_sql("CREATE INDEX IF NOT EXISTS user_id_archived_idx ON chat (user_id, archived);")
        database.execute_sql("CREATE INDEX IF NOT EXISTS updated_at_user_id_idx ON chat (updated_at, user_id);")
        database.execute_sql("CREATE INDEX IF NOT EXISTS folder_id_user_id_idx ON chat (folder_id, user_id);")
        print("✅ Created indexes for 'chat' table")
    except Exception as e:
        print(f"⚠️  Error creating indexes: {e}")


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback schema sync changes."""

    # Drop added columns
    try:
        database.execute_sql("ALTER TABLE chat DROP COLUMN IF EXISTS pinned;")
        database.execute_sql("ALTER TABLE chat DROP COLUMN IF EXISTS meta;")
        database.execute_sql("ALTER TABLE chat DROP COLUMN IF EXISTS folder_id;")
        database.execute_sql("ALTER TABLE \"user\" DROP COLUMN IF EXISTS username;")
        database.execute_sql("ALTER TABLE model DROP COLUMN IF EXISTS access_control;")
        database.execute_sql("ALTER TABLE tag DROP COLUMN IF EXISTS meta;")
        database.execute_sql("ALTER TABLE file DROP COLUMN IF EXISTS hash;")
    except Exception as e:
        print(f"Error during rollback: {e}")

    # Drop created tables
    tables_to_drop = [
        "folder_user_permission", "folder_chat", "oauth_session", "note",
        "message_reaction", "message", "channel_member", "channel",
        "feedback", "group", "folder", "knowledge", "config"
    ]

    for table in tables_to_drop:
        try:
            database.execute_sql(f"DROP TABLE IF EXISTS {table} CASCADE;")
        except Exception as e:
            print(f"Error dropping {table}: {e}")
