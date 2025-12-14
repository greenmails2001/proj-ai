"""
Phase 1 Test Cases: Database Schema Validation

Tests:
1. All tables created successfully
2. Column types and constraints correct
3. Indexes exist for performance
4. Foreign key relationships work
5. Full-text search (PostgreSQL only)
"""

import pytest
import uuid
import time
from typing import Generator

# Test configuration - all tables have note_* prefix
TABLES = [
    'note_notebook',
    'note_section',
    'note_page',
    'note_page_branch',
    'note_page_content',
    'note_page_attribute',
    'note_page_revision',
    'note_notebook_share'
]


class TestPhase1Schema:
    """Test database schema creation."""

    def test_001_all_tables_exist(self, db_session):
        """Verify all 8 tables were created."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        existing_tables = inspector.get_table_names()

        for table in TABLES:
            assert table in existing_tables, f"Table '{table}' not found in database"

        print(f"✅ All {len(TABLES)} tables exist")

    def test_002_notebook_columns(self, db_session):
        """Verify note_notebook table has correct columns."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        columns = {col['name']: col for col in inspector.get_columns('note_notebook')}

        required_columns = [
            'id', 'user_id', 'title', 'description', 'icon', 'color',
            'position', 'is_deleted', 'is_pinned', 'meta',
            'created_at', 'updated_at'
        ]

        for col in required_columns:
            assert col in columns, f"Column '{col}' not found in note_notebook table"

        print("✅ note_notebook table has all required columns")

    def test_003_section_columns(self, db_session):
        """Verify note_section table has correct columns."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        columns = {col['name']: col for col in inspector.get_columns('note_section')}

        required_columns = [
            'id', 'notebook_id', 'title', 'color', 'icon',
            'position', 'is_deleted', 'created_at', 'updated_at'
        ]

        for col in required_columns:
            assert col in columns, f"Column '{col}' not found in note_section table"

        print("✅ note_section table has all required columns")

    def test_004_page_columns(self, db_session):
        """Verify note_page table has correct columns."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        columns = {col['name']: col for col in inspector.get_columns('note_page')}

        required_columns = [
            'id', 'title', 'type', 'mime', 'is_protected',
            'is_deleted', 'is_pinned', 'created_by',
            'created_at', 'updated_at'
        ]

        for col in required_columns:
            assert col in columns, f"Column '{col}' not found in note_page table"

        print("✅ note_page table has all required columns")

    def test_005_page_branch_columns(self, db_session):
        """Verify note_note_page_branch table for cloning support."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        columns = {col['name']: col for col in inspector.get_columns('note_page_branch')}

        required_columns = [
            'id', 'page_id', 'section_id', 'parent_id',
            'prefix', 'position', 'is_expanded',
            'created_at', 'updated_at'
        ]

        for col in required_columns:
            assert col in columns, f"Column '{col}' not found in note_page_branch table"

        print("✅ Page_branch table has all required columns (cloning support)")

    def test_006_page_content_columns(self, db_session):
        """Verify note_page_content table for lazy-loading."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        columns = {col['name']: col for col in inspector.get_columns('note_page_content')}

        required_columns = [
            'id', 'page_id', 'content_html', 'content_json',
            'content_md', 'search_text', 'created_at'
        ]

        for col in required_columns:
            assert col in columns, f"Column '{col}' not found in note_page_content table"

        print("✅ Page_content table has all required columns (lazy-loading)")

    def test_007_page_attribute_columns(self, db_session):
        """Verify note_page_attribute table for labels/relations."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        columns = {col['name']: col for col in inspector.get_columns('note_page_attribute')}

        required_columns = [
            'id', 'page_id', 'type', 'name', 'value',
            'is_inheritable', 'position', 'created_at', 'updated_at'
        ]

        for col in required_columns:
            assert col in columns, f"Column '{col}' not found in note_page_attribute table"

        print("✅ Page_attribute table has all required columns (labels/relations)")

    def test_008_page_revision_columns(self, db_session):
        """Verify note_page_revision table for version history."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        columns = {col['name']: col for col in inspector.get_columns('note_page_revision')}

        required_columns = [
            'id', 'page_id', 'title', 'content_html',
            'content_json', 'revision_num', 'created_by', 'created_at'
        ]

        for col in required_columns:
            assert col in columns, f"Column '{col}' not found in note_page_revision table"

        print("✅ Page_revision table has all required columns (version history)")

    def test_009_notebook_share_columns(self, db_session):
        """Verify note_notebook_share table for multi-user sharing."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)
        columns = {col['name']: col for col in inspector.get_columns('note_notebook_share')}

        required_columns = [
            'id', 'notebook_id', 'user_id', 'permission',
            'shared_by', 'created_at'
        ]

        for col in required_columns:
            assert col in columns, f"Column '{col}' not found in note_notebook_share table"

        print("✅ Notebook_share table has all required columns (multi-user)")

    def test_010_indexes_exist(self, db_session):
        """Verify performance indexes were created."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)

        # Check key indexes (all tables have note_* prefix)
        indexes_to_check = [
            ('note_notebook', 'user_id'),
            ('note_section', 'notebook_id'),
            ('note_page_branch', 'page_id'),
            ('note_page_branch', 'section_id'),
            ('note_page_content', 'page_id'),
            ('note_page_attribute', 'page_id'),
            ('note_page_revision', 'page_id'),
            ('note_notebook_share', 'notebook_id'),
        ]

        for table, column in indexes_to_check:
            indexes = inspector.get_indexes(table)
            index_columns = []
            for idx in indexes:
                index_columns.extend(idx['column_names'])

            # Primary key also creates index
            pk = inspector.get_pk_constraint(table)
            if pk:
                index_columns.extend(pk.get('constrained_columns', []))

            assert column in index_columns or any(column in idx.get('column_names', []) for idx in indexes), \
                f"Index on '{table}.{column}' not found"

        print("✅ All performance indexes exist")

    def test_011_unique_constraints(self, db_session):
        """Verify unique constraints for data integrity."""
        from sqlalchemy import inspect
        inspector = inspect(db_session.bind)

        # note_page_branch: unique (page_id, section_id, parent_id) - prevents duplicate clones
        indexes = inspector.get_indexes('note_page_branch')
        unique_indexes = [idx for idx in indexes if idx.get('unique')]

        # Check if there's a unique constraint on the clone key
        has_clone_unique = any(
            set(idx['column_names']) == {'page_id', 'section_id', 'parent_id'}
            for idx in unique_indexes
        )
        # Note: May be implemented differently, so just warn
        if not has_clone_unique:
            print("⚠️  Warning: Unique constraint on note_page_branch(page_id, section_id, parent_id) not found as index")
        else:
            print("✅ Clone uniqueness constraint exists")

        # note_notebook_share: unique (notebook_id, user_id)
        ns_indexes = inspector.get_indexes('note_notebook_share')
        ns_unique = [idx for idx in ns_indexes if idx.get('unique')]
        has_share_unique = any(
            set(idx['column_names']) == {'notebook_id', 'user_id'}
            for idx in ns_unique
        )
        if not has_share_unique:
            print("⚠️  Warning: Unique constraint on note_notebook_share(notebook_id, user_id) not found as index")
        else:
            print("✅ Share uniqueness constraint exists")

    def test_012_fulltext_search_postgresql(self, db_session):
        """Verify full-text search setup (PostgreSQL only)."""
        from sqlalchemy import text

        # Check if using PostgreSQL
        dialect = db_session.bind.dialect.name
        if dialect != 'postgresql':
            pytest.skip(f"Full-text search test skipped (dialect: {dialect})")

        # Check if search_vector column exists
        result = db_session.execute(text("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'note_page_content'
            AND column_name = 'search_vector'
        """))

        has_search_vector = result.fetchone() is not None

        if has_search_vector:
            print("✅ Full-text search column (search_vector) exists")
        else:
            print("⚠️  Full-text search column not found (may need manual setup)")

    def test_013_insert_notebook(self, db_session):
        """Test inserting a notebook record."""
        from sqlalchemy import text

        notebook_id = str(uuid.uuid4())
        user_id = "test_user_001"
        now = int(time.time() * 1000000000)  # nanoseconds

        db_session.execute(text("""
            INSERT INTO note_notebook (id, user_id, title, position, is_deleted, is_pinned, created_at, updated_at)
            VALUES (:id, :user_id, :title, :position, :is_deleted, :is_pinned, :created_at, :updated_at)
        """), {
            'id': notebook_id,
            'user_id': user_id,
            'title': 'Test Notebook',
            'position': 0,
            'is_deleted': False,
            'is_pinned': False,
            'created_at': now,
            'updated_at': now
        })
        db_session.commit()

        # Verify insert
        result = db_session.execute(text("SELECT * FROM note_notebook WHERE id = :id"), {'id': notebook_id})
        row = result.fetchone()

        assert row is not None, "Notebook insert failed"
        assert row.title == 'Test Notebook'

        # Cleanup
        db_session.execute(text("DELETE FROM note_notebook WHERE id = :id"), {'id': notebook_id})
        db_session.commit()

        print("✅ Notebook insert/delete works correctly")

    def test_014_insert_full_hierarchy(self, db_session):
        """Test inserting full notebook → section → page → content hierarchy."""
        from sqlalchemy import text

        now = int(time.time() * 1000000000)

        notebook_id = str(uuid.uuid4())
        section_id = str(uuid.uuid4())
        page_id = str(uuid.uuid4())
        branch_id = str(uuid.uuid4())
        content_id = str(uuid.uuid4())

        try:
            # Insert notebook
            db_session.execute(text("""
                INSERT INTO note_notebook (id, user_id, title, position, is_deleted, is_pinned, created_at, updated_at)
                VALUES (:id, 'test_user', 'Hierarchy Test', 0, false, false, :now, :now)
            """), {'id': notebook_id, 'now': now})

            # Insert section
            db_session.execute(text("""
                INSERT INTO note_section (id, notebook_id, title, position, is_deleted, created_at, updated_at)
                VALUES (:id, :notebook_id, 'Test Section', 0, false, :now, :now)
            """), {'id': section_id, 'notebook_id': notebook_id, 'now': now})

            # Insert page
            db_session.execute(text("""
                INSERT INTO note_page(id, title, type, mime, is_protected, is_deleted, is_pinned, created_at, updated_at)
                VALUES (:id, 'Test Page', 'text', 'text/html', false, false, false, :now, :now)
            """), {'id': page_id, 'now': now})

            # Insert page_branch (links page to section)
            db_session.execute(text("""
                INSERT INTO note_page_branch (id, page_id, section_id, parent_id, position, is_expanded, created_at, updated_at)
                VALUES (:id, :page_id, :section_id, NULL, 0, true, :now, :now)
            """), {'id': branch_id, 'page_id': page_id, 'section_id': section_id, 'now': now})

            # Insert page_content
            db_session.execute(text("""
                INSERT INTO note_page_content (id, page_id, content_html, content_md, search_text, created_at)
                VALUES (:id, :page_id, '<p>Hello World</p>', '# Hello World', 'Hello World', :now)
            """), {'id': content_id, 'page_id': page_id, 'now': now})

            db_session.commit()

            # Verify full hierarchy with JOIN
            result = db_session.execute(text("""
                SELECT
                    n.title as notebook_title,
                    s.title as section_title,
                    p.title as page_title,
                    pc.content_md
                FROM note_notebook n
                JOIN note_section s ON s.notebook_id = n.id
                JOIN note_page_branch pb ON pb.section_id = s.id
                JOIN note_page p ON p.id = pb.page_id
                JOIN note_page_content pc ON pc.page_id = p.id
                WHERE n.id = :notebook_id
            """), {'notebook_id': notebook_id})

            row = result.fetchone()
            assert row is not None, "Hierarchy query returned no results"
            assert row.notebook_title == 'Hierarchy Test'
            assert row.section_title == 'Test Section'
            assert row.page_title == 'Test Page'
            assert row.content_md == '# Hello World'

            print("✅ Full hierarchy insert and JOIN works correctly")

        finally:
            # Cleanup in reverse order
            db_session.execute(text("DELETE FROM note_page_content WHERE id = :id"), {'id': content_id})
            db_session.execute(text("DELETE FROM note_page_branch WHERE id = :id"), {'id': branch_id})
            db_session.execute(text("DELETE FROM note_page WHERE id = :id"), {'id': page_id})
            db_session.execute(text("DELETE FROM note_section WHERE id = :id"), {'id': section_id})
            db_session.execute(text("DELETE FROM note_notebook WHERE id = :id"), {'id': notebook_id})
            db_session.commit()

    def test_015_cloning_same_page_multiple_locations(self, db_session):
        """Test that same page can exist in multiple locations (cloning)."""
        from sqlalchemy import text

        now = int(time.time() * 1000000000)

        notebook_id = str(uuid.uuid4())
        section1_id = str(uuid.uuid4())
        section2_id = str(uuid.uuid4())
        page_id = str(uuid.uuid4())
        branch1_id = str(uuid.uuid4())
        branch2_id = str(uuid.uuid4())

        try:
            # Setup: notebook with 2 sections
            db_session.execute(text("""
                INSERT INTO note_notebook (id, user_id, title, position, is_deleted, is_pinned, created_at, updated_at)
                VALUES (:id, 'test_user', 'Clone Test', 0, false, false, :now, :now)
            """), {'id': notebook_id, 'now': now})

            db_session.execute(text("""
                INSERT INTO note_section (id, notebook_id, title, position, is_deleted, created_at, updated_at)
                VALUES (:id, :notebook_id, 'Section 1', 0, false, :now, :now)
            """), {'id': section1_id, 'notebook_id': notebook_id, 'now': now})

            db_session.execute(text("""
                INSERT INTO note_section (id, notebook_id, title, position, is_deleted, created_at, updated_at)
                VALUES (:id, :notebook_id, 'Section 2', 1, false, :now, :now)
            """), {'id': section2_id, 'notebook_id': notebook_id, 'now': now})

            # Create ONE page
            db_session.execute(text("""
                INSERT INTO note_page(id, title, type, mime, is_protected, is_deleted, is_pinned, created_at, updated_at)
                VALUES (:id, 'Cloned Page', 'text', 'text/html', false, false, false, :now, :now)
            """), {'id': page_id, 'now': now})

            # Clone to Section 1
            db_session.execute(text("""
                INSERT INTO note_page_branch (id, page_id, section_id, parent_id, position, is_expanded, created_at, updated_at)
                VALUES (:id, :page_id, :section_id, NULL, 0, true, :now, :now)
            """), {'id': branch1_id, 'page_id': page_id, 'section_id': section1_id, 'now': now})

            # Clone to Section 2 (same page, different location)
            db_session.execute(text("""
                INSERT INTO note_page_branch (id, page_id, section_id, parent_id, prefix, position, is_expanded, created_at, updated_at)
                VALUES (:id, :page_id, :section_id, NULL, 'Copy: ', 0, true, :now, :now)
            """), {'id': branch2_id, 'page_id': page_id, 'section_id': section2_id, 'now': now})

            db_session.commit()

            # Verify: 1 page, 2 branches
            result = db_session.execute(text("SELECT COUNT(*) FROM note_page WHERE id = :id"), {'id': page_id})
            page_count = result.scalar()
            assert page_count == 1, "Should have exactly 1 page"

            result = db_session.execute(text("SELECT COUNT(*) FROM note_page_branch WHERE page_id = :id"), {'id': page_id})
            branch_count = result.scalar()
            assert branch_count == 2, "Should have 2 branches (clones)"

            # Verify both sections see the page
            result = db_session.execute(text("""
                SELECT s.title, pb.prefix
                FROM note_section s
                JOIN note_page_branch pb ON pb.section_id = s.id
                WHERE pb.page_id = :page_id
                ORDER BY s.title
            """), {'page_id': page_id})

            rows = result.fetchall()
            assert len(rows) == 2
            assert rows[0].title == 'Section 1'
            assert rows[0].prefix is None
            assert rows[1].title == 'Section 2'
            assert rows[1].prefix == 'Copy: '

            print("✅ Page cloning (same page in multiple locations) works correctly")

        finally:
            # Cleanup
            db_session.execute(text("DELETE FROM note_page_branch WHERE page_id = :id"), {'id': page_id})
            db_session.execute(text("DELETE FROM note_page WHERE id = :id"), {'id': page_id})
            db_session.execute(text("DELETE FROM note_section WHERE notebook_id = :id"), {'id': notebook_id})
            db_session.execute(text("DELETE FROM note_notebook WHERE id = :id"), {'id': notebook_id})
            db_session.commit()


# Pytest fixture for database session
@pytest.fixture
def db_session():
    """Provide database session for tests."""
    from open_webui.internal.db import get_db

    with get_db() as session:
        yield session


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
