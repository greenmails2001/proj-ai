"""
Migration 035: Add Trilium Content Chunks

Adds:
- note_page_chunk: Stores content split into chunks for progressive loading
- note_content_cache: Database-level cache for rendered content
- Additional columns to note_page_content for chunk metadata

Performance optimization for large content pages.
"""

import logging

log = logging.getLogger(__name__)
log.setLevel(logging.INFO)


def upgrade():
    """Run migration"""
    from sqlalchemy import text, inspect
    from open_webui.internal.db import engine

    with engine.connect() as conn:
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()

        # 1. Create note_page_chunk table
        if "note_page_chunk" not in existing_tables:
            log.info("Creating note_page_chunk table...")
            conn.execute(text("""
                CREATE TABLE note_page_chunk (
                    id VARCHAR(36) PRIMARY KEY,
                    page_id VARCHAR(36) NOT NULL,
                    chunk_index INTEGER NOT NULL DEFAULT 0,
                    chunk_type VARCHAR(20) DEFAULT 'text',
                    content_html TEXT,
                    content_json TEXT,
                    content_size INTEGER DEFAULT 0,
                    search_text TEXT,
                    created_at BIGINT NOT NULL,
                    updated_at BIGINT NOT NULL,

                    CONSTRAINT fk_chunk_page FOREIGN KEY (page_id)
                        REFERENCES note_page(id) ON DELETE CASCADE
                )
            """))

            conn.execute(text("""
                CREATE INDEX idx_chunk_page_idx ON note_page_chunk(page_id, chunk_index)
            """))
            conn.execute(text("""
                CREATE INDEX idx_chunk_type ON note_page_chunk(chunk_type)
            """))
            log.info("Created note_page_chunk table with indexes")

        # 2. Create note_content_cache table
        if "note_content_cache" not in existing_tables:
            log.info("Creating note_content_cache table...")
            conn.execute(text("""
                CREATE TABLE note_content_cache (
                    page_id VARCHAR(36) PRIMARY KEY,
                    full_html TEXT,
                    full_json TEXT,
                    cache_version INTEGER DEFAULT 1,
                    cached_at BIGINT NOT NULL,
                    expires_at BIGINT NOT NULL,

                    CONSTRAINT fk_cache_page FOREIGN KEY (page_id)
                        REFERENCES note_page(id) ON DELETE CASCADE
                )
            """))
            log.info("Created note_content_cache table")

        # 3. Add columns to note_page_content if not exist
        existing_columns = [col["name"] for col in inspector.get_columns("note_page_content")]

        new_columns = [
            ("total_chunks", "INTEGER DEFAULT 1"),
            ("total_size", "INTEGER DEFAULT 0"),
            ("preview_html", "TEXT"),
            ("is_chunked", "BOOLEAN DEFAULT FALSE"),
            ("cache_version", "INTEGER DEFAULT 1"),
        ]

        for col_name, col_def in new_columns:
            if col_name not in existing_columns:
                log.info(f"Adding column {col_name} to note_page_content...")
                conn.execute(text(f"""
                    ALTER TABLE note_page_content ADD COLUMN {col_name} {col_def}
                """))

        conn.commit()
        log.info("Migration 035 completed successfully")


def downgrade():
    """Rollback migration"""
    from sqlalchemy import text
    from open_webui.internal.db import engine

    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS note_content_cache CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS note_page_chunk CASCADE"))
        conn.commit()
        log.info("Migration 035 rolled back")
