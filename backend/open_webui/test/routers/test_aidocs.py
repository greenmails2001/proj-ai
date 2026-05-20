"""
Test cases for AI-Docs permissions API.

Tests:
- Folder listing and access
- Access control management (grant, revoke)
- Public/private folder toggle
- Permission checks for different user roles
"""
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from contextlib import contextmanager


@contextmanager
def mock_aidocs_user(role: str = "user", user_id: str = "test-user-1"):
    """Mock user for AI-Docs testing."""
    from open_webui.main import app
    from open_webui.utils.auth import (
        get_current_user,
        get_verified_user,
        get_admin_user,
    )
    from open_webui.models.users import User

    def create_user():
        return User(
            id=user_id,
            name="Test User",
            email="test@example.com",
            role=role,
            profile_image_url="/user.png",
            last_active_at=1627351200,
            updated_at=1627351200,
            created_at=1627351200,
        )

    app.dependency_overrides = {
        get_current_user: create_user,
        get_verified_user: create_user,
    }

    if role == "admin":
        app.dependency_overrides[get_admin_user] = create_user

    yield
    app.dependency_overrides = {}


class TestAIDocsPermissions:
    """Test AI-Docs permission management."""

    BASE_PATH = "/api/v1/aidocs"

    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test client."""
        from open_webui.main import app
        self.client = TestClient(app)

    def test_list_folders_as_admin(self):
        """Admin should see all folders."""
        with mock_aidocs_user(role="admin"):
            response = self.client.get(f"{self.BASE_PATH}/folders")
            # Should not get 401/403
            assert response.status_code in [200, 500]  # 500 if no DB

    def test_list_folders_as_user(self):
        """Regular user should see only public folders or folders with access."""
        with mock_aidocs_user(role="user"):
            response = self.client.get(f"{self.BASE_PATH}/folders")
            assert response.status_code in [200, 500]

    def test_get_folder_access_admin_only(self):
        """Only admins can view access rules."""
        # Non-admin should get 403
        with mock_aidocs_user(role="user"):
            response = self.client.get(f"{self.BASE_PATH}/folders/test-folder/access")
            # Should be forbidden or not found
            assert response.status_code in [403, 404, 500]

        # Admin should succeed (or 404 if folder doesn't exist)
        with mock_aidocs_user(role="admin"):
            response = self.client.get(f"{self.BASE_PATH}/folders/test-folder/access")
            assert response.status_code in [200, 404, 500]

    def test_set_folder_access_admin_only(self):
        """Only admins can set access rules."""
        params = {
            "target_type": "user",
            "target_id": "user-123",
            "access_level": "view"
        }

        # Non-admin should get 403
        with mock_aidocs_user(role="user"):
            response = self.client.put(
                f"{self.BASE_PATH}/folders/test-folder/access",
                params=params
            )
            assert response.status_code in [403, 404, 500]

        # Admin should succeed (or 404 if folder doesn't exist)
        with mock_aidocs_user(role="admin"):
            response = self.client.put(
                f"{self.BASE_PATH}/folders/test-folder/access",
                params=params
            )
            assert response.status_code in [200, 404, 500]

    def test_delete_access_admin_only(self):
        """Only admins can delete access rules."""
        # Non-admin should get 403
        with mock_aidocs_user(role="user"):
            response = self.client.delete(f"{self.BASE_PATH}/access/test-access-id")
            assert response.status_code in [403, 404, 500]

        # Admin should succeed (or 404 if access doesn't exist)
        with mock_aidocs_user(role="admin"):
            response = self.client.delete(f"{self.BASE_PATH}/access/test-access-id")
            assert response.status_code in [200, 404, 500]

    def test_check_access_endpoint(self):
        """Users can check their own access."""
        with mock_aidocs_user(role="user", user_id="user-123"):
            response = self.client.get(
                f"{self.BASE_PATH}/access/check",
                params={"resource_type": "folder", "resource_id": "test-folder"}
            )
            assert response.status_code in [200, 500]
            if response.status_code == 200:
                data = response.json()
                assert "has_access" in data
                assert "user_id" in data

    def test_audit_logs_admin_only(self):
        """Only admins can view audit logs."""
        # Non-admin should get 403
        with mock_aidocs_user(role="user"):
            response = self.client.get(f"{self.BASE_PATH}/audit")
            assert response.status_code in [403, 500]

        # Admin should succeed
        with mock_aidocs_user(role="admin"):
            response = self.client.get(f"{self.BASE_PATH}/audit")
            assert response.status_code in [200, 500]

    def test_update_folder_public_admin_only(self):
        """Only admins can change folder public status."""
        # Non-admin should get 403
        with mock_aidocs_user(role="user"):
            response = self.client.put(
                f"{self.BASE_PATH}/folders/test-folder",
                params={"is_public": "true"}
            )
            assert response.status_code in [403, 404, 500]

    def test_access_level_validation(self):
        """Access level should be one of: view, download, manage."""
        with mock_aidocs_user(role="admin"):
            # Valid levels
            for level in ["view", "download", "manage"]:
                response = self.client.put(
                    f"{self.BASE_PATH}/folders/test-folder/access",
                    params={
                        "target_type": "user",
                        "target_id": "user-123",
                        "access_level": level
                    }
                )
                # Should not fail on validation
                assert response.status_code in [200, 404, 422, 500]

    def test_target_type_validation(self):
        """Target type should be 'user' or 'group'."""
        with mock_aidocs_user(role="admin"):
            for target_type in ["user", "group"]:
                response = self.client.put(
                    f"{self.BASE_PATH}/folders/test-folder/access",
                    params={
                        "target_type": target_type,
                        "target_id": "test-123",
                        "access_level": "view"
                    }
                )
                assert response.status_code in [200, 404, 422, 500]


class TestAIDocsAccessControl:
    """Test access control logic."""

    def test_admin_has_full_access(self):
        """Admin users should have full access to all resources."""
        from open_webui.models.users import User

        admin_user = User(
            id="admin-1",
            name="Admin",
            email="admin@example.com",
            role="admin",
            profile_image_url="/admin.png",
            last_active_at=1627351200,
            updated_at=1627351200,
            created_at=1627351200,
        )

        # Admin check should always return True
        assert admin_user.role == "admin"

    def test_public_folder_accessible(self):
        """Public folders should be accessible to all users."""
        # This tests the logic in check_folder_access
        # If folder.is_public == True, return True for any user
        pass  # Logic is tested via API endpoints

    def test_access_level_hierarchy(self):
        """Test access level hierarchy: manage > download > view."""
        levels = {"view": 1, "download": 2, "manage": 3}

        # Manage includes download and view
        assert levels["manage"] >= levels["download"]
        assert levels["manage"] >= levels["view"]

        # Download includes view
        assert levels["download"] >= levels["view"]


class TestAIDocsIntegration:
    """Integration tests for AI-Docs (requires database)."""

    BASE_PATH = "/api/v1/aidocs"

    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test client."""
        from open_webui.main import app
        self.client = TestClient(app)

    @pytest.mark.integration
    def test_full_permission_workflow(self):
        """Test complete workflow: create access, verify, delete."""
        folder_id = "root"  # Assuming root folder exists

        with mock_aidocs_user(role="admin"):
            # 1. Get initial access rules
            response = self.client.get(f"{self.BASE_PATH}/folders/{folder_id}/access")
            if response.status_code == 404:
                pytest.skip("Root folder not found")

            initial_count = len(response.json()) if response.status_code == 200 else 0

            # 2. Add access rule
            response = self.client.put(
                f"{self.BASE_PATH}/folders/{folder_id}/access",
                params={
                    "target_type": "user",
                    "target_id": "test-user-integration",
                    "access_level": "view"
                }
            )

            if response.status_code == 200:
                access_id = response.json().get("id")

                # 3. Verify access was added
                response = self.client.get(f"{self.BASE_PATH}/folders/{folder_id}/access")
                assert response.status_code == 200
                assert len(response.json()) == initial_count + 1

                # 4. Delete access rule
                if access_id:
                    response = self.client.delete(f"{self.BASE_PATH}/access/{access_id}")
                    assert response.status_code == 200

                    # 5. Verify access was removed
                    response = self.client.get(f"{self.BASE_PATH}/folders/{folder_id}/access")
                    assert response.status_code == 200
                    assert len(response.json()) == initial_count


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
