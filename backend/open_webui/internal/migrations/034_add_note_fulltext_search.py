"""Peewee migrations -- 034_add_note_fulltext_search.py.

Add PostgreSQL full-text search capabilities to note_page_content table.
This migration runs AFTER 033_add_trilium_notes creates the tables.

Objects created (all with note_* prefix):
- Column: note_page_content.search_vector (tsvector)
- Index: idx_note_page_content_search (GIN index)
- Function: note_page_content_search_trigger()
- Trigger: note_tsvector_update
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Add PostgreSQL full-text search to note_page_content."""

    # Check if PostgreSQL
    is_postgres = 'postgres' in database.__class__.__name__.lower()

    if not is_postgres:
        print("Note: Full-text search only available on PostgreSQL. Skipping.")
        return

    try:
        # Add tsvector column for full-text search
        database.execute_sql('''
            ALTER TABLE note_page_content
            ADD COLUMN IF NOT EXISTS search_vector tsvector;
        ''')
        print("✅ Added search_vector column to note_page_content")

        # Create GIN index for fast full-text search
        database.execute_sql('''
            CREATE INDEX IF NOT EXISTS idx_note_page_content_search
            ON note_page_content USING GIN(search_vector);
        ''')
        print("✅ Created idx_note_page_content_search GIN index")

        # Create trigger function to auto-update search_vector
        database.execute_sql('''
            CREATE OR REPLACE FUNCTION note_page_content_search_trigger()
            RETURNS trigger AS $$
            BEGIN
                NEW.search_vector := to_tsvector('english', COALESCE(NEW.search_text, ''));
                RETURN NEW;
            END
            $$ LANGUAGE plpgsql;
        ''')
        print("✅ Created note_page_content_search_trigger() function")

        # Create trigger on note_page_content table
        database.execute_sql('''
            DROP TRIGGER IF EXISTS note_tsvector_update ON note_page_content;
            CREATE TRIGGER note_tsvector_update
            BEFORE INSERT OR UPDATE ON note_page_content
            FOR EACH ROW EXECUTE FUNCTION note_page_content_search_trigger();
        ''')
        print("✅ Created note_tsvector_update trigger")

        print("============================================================")
        print("✅ Migration 034 completed - Full-text search enabled")
        print("============================================================")

    except Exception as e:
        print(f"❌ Full-text search setup failed: {e}")
        raise


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: remove full-text search objects."""

    is_postgres = 'postgres' in database.__class__.__name__.lower()

    if not is_postgres:
        return

    try:
        database.execute_sql('DROP TRIGGER IF EXISTS note_tsvector_update ON note_page_content;')
        database.execute_sql('DROP FUNCTION IF EXISTS note_page_content_search_trigger();')
        database.execute_sql('DROP INDEX IF EXISTS idx_note_page_content_search;')
        database.execute_sql('ALTER TABLE note_page_content DROP COLUMN IF EXISTS search_vector;')
        print("✅ Rollback 034 completed - Full-text search removed")
    except Exception as e:
        print(f"Note: Rollback 034 partial: {e}")
