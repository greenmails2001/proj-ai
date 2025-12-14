"""
API Integration Tests for WebUI Trilium Notes Module

These tests validate the actual API endpoints against expected behavior.
Run with real database using pytest markers.

Run: pytest tests/trilium/test_trilium_api_integration.py -v -m integration
"""

import pytest
import uuid
from typing import Optional
from datetime import datetime

# Mark all tests in this module as integration tests
pytestmark = pytest.mark.integration


# =================================================================
# API Integration Tests - Notebooks
# =================================================================

class TestNotebooksAPIIntegration:
    """Integration tests for /trilium/notebooks endpoints"""

    @pytest.fixture
    def auth_headers(self, test_user_token):
        return {"Authorization": f"Bearer {test_user_token}"}

    @pytest.mark.asyncio
    async def test_create_and_retrieve_notebook(self, client, auth_headers):
        """Create notebook and verify it can be retrieved"""
        # Create
        create_response = await client.post(
            "/trilium/notebooks",
            json={"title": "Test Notebook", "icon": "📔"},
            headers=auth_headers
        )
        assert create_response.status_code == 200
        notebook = create_response.json()
        assert notebook["title"] == "Test Notebook"
        notebook_id = notebook["id"]

        # Retrieve
        get_response = await client.get(
            f"/trilium/notebooks/{notebook_id}",
            headers=auth_headers
        )
        assert get_response.status_code == 200
        assert get_response.json()["title"] == "Test Notebook"

    @pytest.mark.asyncio
    async def test_update_notebook(self, client, auth_headers, created_notebook):
        """Update notebook title and verify change"""
        notebook_id = created_notebook["id"]

        update_response = await client.put(
            f"/trilium/notebooks/{notebook_id}",
            json={"title": "Updated Title", "description": "New description"},
            headers=auth_headers
        )
        assert update_response.status_code == 200

        get_response = await client.get(
            f"/trilium/notebooks/{notebook_id}",
            headers=auth_headers
        )
        assert get_response.json()["title"] == "Updated Title"
        assert get_response.json()["description"] == "New description"

    @pytest.mark.asyncio
    async def test_soft_delete_notebook(self, client, auth_headers, created_notebook):
        """Soft delete hides notebook but preserves data"""
        notebook_id = created_notebook["id"]

        # Delete
        delete_response = await client.delete(
            f"/trilium/notebooks/{notebook_id}",
            headers=auth_headers
        )
        assert delete_response.status_code == 200

        # Not visible in list
        list_response = await client.get(
            "/trilium/notebooks",
            headers=auth_headers
        )
        notebook_ids = [n["id"] for n in list_response.json()]
        assert notebook_id not in notebook_ids

        # Visible with include_deleted
        list_deleted_response = await client.get(
            "/trilium/notebooks?include_deleted=true",
            headers=auth_headers
        )
        notebook_ids_deleted = [n["id"] for n in list_deleted_response.json()]
        assert notebook_id in notebook_ids_deleted


# =================================================================
# API Integration Tests - Sections
# =================================================================

class TestSectionsAPIIntegration:
    """Integration tests for /trilium/sections endpoints"""

    @pytest.mark.asyncio
    async def test_create_section_in_notebook(self, client, auth_headers, created_notebook):
        """Create section within existing notebook"""
        response = await client.post(
            "/trilium/sections",
            json={
                "notebook_id": created_notebook["id"],
                "title": "First Section",
                "icon": "📋"
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        section = response.json()
        assert section["title"] == "First Section"
        assert section["notebook_id"] == created_notebook["id"]

    @pytest.mark.asyncio
    async def test_get_sections_ordered(self, client, auth_headers, created_notebook):
        """Sections returned in position order"""
        notebook_id = created_notebook["id"]

        # Create sections in reverse order
        for i, title in enumerate(["Third", "First", "Second"]):
            await client.post(
                "/trilium/sections",
                json={
                    "notebook_id": notebook_id,
                    "title": title,
                    "position": [30, 10, 20][i]  # Out of alphabetical order
                },
                headers=auth_headers
            )

        # Retrieve and check order
        response = await client.get(
            f"/trilium/notebooks/{notebook_id}/sections",
            headers=auth_headers
        )
        sections = response.json()
        titles = [s["title"] for s in sections]
        assert titles == ["First", "Second", "Third"]  # By position


# =================================================================
# API Integration Tests - Pages
# =================================================================

class TestPagesAPIIntegration:
    """Integration tests for /trilium/pages endpoints"""

    @pytest.mark.asyncio
    async def test_create_root_page(self, client, auth_headers, created_section):
        """Create page at root level (no parent)"""
        response = await client.post(
            "/trilium/pages",
            json={
                "section_id": created_section["id"],
                "title": "Root Page",
                "type": "text"
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        page = response.json()
        assert page["title"] == "Root Page"
        assert page["branch"]["parent_id"] is None

    @pytest.mark.asyncio
    async def test_create_child_page(self, client, auth_headers, created_section, created_page):
        """Create page as child of existing page"""
        response = await client.post(
            "/trilium/pages",
            json={
                "section_id": created_section["id"],
                "title": "Child Page",
                "type": "text",
                "parent_id": created_page["id"]
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        child = response.json()
        assert child["branch"]["parent_id"] == created_page["id"]

    @pytest.mark.asyncio
    async def test_get_child_pages(self, client, auth_headers, created_page_with_children):
        """GET /pages/{id}/children returns child pages"""
        parent_id = created_page_with_children["id"]

        response = await client.get(
            f"/trilium/pages/{parent_id}/children",
            headers=auth_headers
        )
        assert response.status_code == 200
        children = response.json()
        assert len(children) > 0
        for child in children:
            assert child["branch"]["parent_id"] == parent_id

    @pytest.mark.asyncio
    async def test_update_page_content(self, client, auth_headers, created_page):
        """Update page content and verify"""
        page_id = created_page["id"]

        # Update content
        update_response = await client.put(
            f"/trilium/pages/{page_id}/content",
            json={
                "content_html": "<p>Updated <strong>content</strong></p>",
                "content_md": "Updated **content**"
            },
            headers=auth_headers
        )
        assert update_response.status_code == 200

        # Verify
        get_response = await client.get(
            f"/trilium/pages/{page_id}",
            headers=auth_headers
        )
        page = get_response.json()
        assert "Updated" in page["content"]["content_html"]

    @pytest.mark.asyncio
    async def test_page_tree_structure(self, client, auth_headers, created_hierarchy):
        """GET /sections/{id}/tree returns full hierarchy"""
        section_id = created_hierarchy["section_id"]

        response = await client.get(
            f"/trilium/sections/{section_id}/tree",
            headers=auth_headers
        )
        assert response.status_code == 200
        tree = response.json()

        # Should include nested children
        def count_pages(pages):
            count = len(pages)
            for page in pages:
                if page.get("children"):
                    count += count_pages(page["children"])
            return count

        assert count_pages(tree) == created_hierarchy["total_pages"]


# =================================================================
# API Integration Tests - Page Cloning
# =================================================================

class TestCloningAPIIntegration:
    """Integration tests for page cloning"""

    @pytest.mark.asyncio
    async def test_clone_page(self, client, auth_headers, created_page, created_section):
        """Clone creates new branch for same page"""
        page_id = created_page["id"]
        original_branch_id = created_page["branch"]["id"]

        response = await client.post(
            "/trilium/pages/clone",
            json={
                "page_id": page_id,
                "target_section_id": created_section["id"],
                "prefix": "Clone of"
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        new_branch = response.json()

        # Same page_id, different branch
        assert new_branch["page_id"] == page_id
        assert new_branch["id"] != original_branch_id
        assert new_branch["prefix"] == "Clone of"

    @pytest.mark.asyncio
    async def test_edit_cloned_page_affects_all(self, client, auth_headers, cloned_page):
        """Editing cloned page affects all instances"""
        page_id = cloned_page["page_id"]

        # Update content
        await client.put(
            f"/trilium/pages/{page_id}/content",
            json={"content_html": "<p>Shared content update</p>"},
            headers=auth_headers
        )

        # Both branches should see same content
        for branch_id in cloned_page["branch_ids"]:
            response = await client.get(
                f"/trilium/pages/{page_id}",
                headers=auth_headers
            )
            assert "Shared content update" in response.json()["content"]["content_html"]


# =================================================================
# API Integration Tests - User State (Tab Persistence)
# =================================================================

class TestUserStateAPIIntegration:
    """Integration tests for user state (tab persistence)"""

    @pytest.mark.asyncio
    async def test_save_and_load_open_tabs(self, client, auth_headers, created_pages):
        """Save open tabs and verify persistence"""
        tabs = [
            {
                "id": str(uuid.uuid4()),
                "pageId": created_pages[0]["id"],
                "notebookId": created_pages[0]["notebook_id"],
                "sectionId": created_pages[0]["section_id"],
                "title": created_pages[0]["title"],
                "icon": "📄"
            },
            {
                "id": str(uuid.uuid4()),
                "pageId": created_pages[1]["id"],
                "notebookId": created_pages[1]["notebook_id"],
                "sectionId": created_pages[1]["section_id"],
                "title": created_pages[1]["title"],
                "icon": "📄"
            }
        ]
        active_tab_id = tabs[0]["id"]

        # Save state
        save_response = await client.put(
            "/trilium/user/state",
            json={
                "open_tabs": tabs,
                "active_tab_id": active_tab_id
            },
            headers=auth_headers
        )
        assert save_response.status_code == 200

        # Load state
        load_response = await client.get(
            "/trilium/user/state",
            headers=auth_headers
        )
        assert load_response.status_code == 200
        state = load_response.json()
        assert len(state["open_tabs"]) == 2
        assert state["active_tab_id"] == active_tab_id

    @pytest.mark.asyncio
    async def test_close_tab_updates_state(self, client, auth_headers, saved_user_state):
        """Closing a tab removes it from open_tabs"""
        state = saved_user_state
        original_count = len(state["open_tabs"])

        # Remove first tab
        remaining_tabs = state["open_tabs"][1:]
        new_active = remaining_tabs[0]["id"] if remaining_tabs else None

        update_response = await client.put(
            "/trilium/user/state",
            json={
                "open_tabs": remaining_tabs,
                "active_tab_id": new_active
            },
            headers=auth_headers
        )
        assert update_response.status_code == 200

        # Verify
        verify_response = await client.get(
            "/trilium/user/state",
            headers=auth_headers
        )
        assert len(verify_response.json()["open_tabs"]) == original_count - 1

    @pytest.mark.asyncio
    async def test_state_isolation_between_users(self, client, user1_headers, user2_headers):
        """User state is isolated per user"""
        # User 1 saves tabs
        await client.put(
            "/trilium/user/state",
            json={"open_tabs": [{"id": "user1-tab", "title": "User1 Tab"}]},
            headers=user1_headers
        )

        # User 2 saves different tabs
        await client.put(
            "/trilium/user/state",
            json={"open_tabs": [{"id": "user2-tab", "title": "User2 Tab"}]},
            headers=user2_headers
        )

        # Verify isolation
        user1_state = await client.get("/trilium/user/state", headers=user1_headers)
        user2_state = await client.get("/trilium/user/state", headers=user2_headers)

        assert user1_state.json()["open_tabs"][0]["id"] == "user1-tab"
        assert user2_state.json()["open_tabs"][0]["id"] == "user2-tab"


# =================================================================
# API Integration Tests - Search
# =================================================================

class TestSearchAPIIntegration:
    """Integration tests for search functionality"""

    @pytest.mark.asyncio
    async def test_search_by_title(self, client, auth_headers, pages_with_content):
        """Search finds pages by title"""
        response = await client.post(
            "/trilium/search",
            json={"query": "Grocery"},  # From sample data
            headers=auth_headers
        )
        assert response.status_code == 200
        results = response.json()
        assert any("Grocery" in r["title"] for r in results)

    @pytest.mark.asyncio
    async def test_search_by_content(self, client, auth_headers, pages_with_content):
        """Search finds pages by content"""
        response = await client.post(
            "/trilium/search",
            json={"query": "unique content phrase"},
            headers=auth_headers
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_search_scoped_to_notebook(self, client, auth_headers, multi_notebook_pages):
        """Search can be scoped to single notebook"""
        notebook_id = multi_notebook_pages["notebook1"]["id"]

        response = await client.post(
            "/trilium/search",
            json={
                "query": "test",
                "notebook_id": notebook_id
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        results = response.json()
        for r in results:
            assert r["notebook_id"] == notebook_id


# =================================================================
# Fixtures for Integration Tests
# =================================================================

@pytest.fixture
async def created_notebook(client, auth_headers):
    """Create and return a notebook"""
    response = await client.post(
        "/trilium/notebooks",
        json={"title": f"Test Notebook {uuid.uuid4().hex[:8]}"},
        headers=auth_headers
    )
    return response.json()


@pytest.fixture
async def created_section(client, auth_headers, created_notebook):
    """Create and return a section"""
    response = await client.post(
        "/trilium/sections",
        json={
            "notebook_id": created_notebook["id"],
            "title": f"Test Section {uuid.uuid4().hex[:8]}"
        },
        headers=auth_headers
    )
    return response.json()


@pytest.fixture
async def created_page(client, auth_headers, created_section):
    """Create and return a page"""
    response = await client.post(
        "/trilium/pages",
        json={
            "section_id": created_section["id"],
            "title": f"Test Page {uuid.uuid4().hex[:8]}",
            "content_html": "<p>Test content</p>"
        },
        headers=auth_headers
    )
    return response.json()


@pytest.fixture
async def created_page_with_children(client, auth_headers, created_section):
    """Create parent page with children"""
    # Create parent
    parent_response = await client.post(
        "/trilium/pages",
        json={
            "section_id": created_section["id"],
            "title": "Parent Page",
            "type": "book"
        },
        headers=auth_headers
    )
    parent = parent_response.json()

    # Create children
    for i in range(3):
        await client.post(
            "/trilium/pages",
            json={
                "section_id": created_section["id"],
                "title": f"Child {i+1}",
                "parent_id": parent["id"]
            },
            headers=auth_headers
        )

    return parent


@pytest.fixture
async def created_hierarchy(client, auth_headers, created_notebook):
    """Create multi-level hierarchy"""
    # Create section
    section_response = await client.post(
        "/trilium/sections",
        json={"notebook_id": created_notebook["id"], "title": "Hierarchy Section"},
        headers=auth_headers
    )
    section = section_response.json()

    # Create 3-level structure
    total_pages = 0

    # Level 1: Root pages
    for i in range(2):
        root_response = await client.post(
            "/trilium/pages",
            json={"section_id": section["id"], "title": f"Root {i+1}", "type": "book"},
            headers=auth_headers
        )
        root = root_response.json()
        total_pages += 1

        # Level 2: Children of root
        for j in range(2):
            child_response = await client.post(
                "/trilium/pages",
                json={
                    "section_id": section["id"],
                    "title": f"Child {i+1}.{j+1}",
                    "parent_id": root["id"]
                },
                headers=auth_headers
            )
            child = child_response.json()
            total_pages += 1

            # Level 3: Grandchildren
            for k in range(2):
                await client.post(
                    "/trilium/pages",
                    json={
                        "section_id": section["id"],
                        "title": f"Grandchild {i+1}.{j+1}.{k+1}",
                        "parent_id": child["id"]
                    },
                    headers=auth_headers
                )
                total_pages += 1

    return {
        "notebook_id": created_notebook["id"],
        "section_id": section["id"],
        "total_pages": total_pages  # 2 + 4 + 8 = 14 pages
    }


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "integration"])
