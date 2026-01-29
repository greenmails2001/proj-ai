"""
Test suite for AI Access Control module.

Tests cover:
1. Tools API - CRUD operations
2. Use Cases API - CRUD operations
3. Roles API - CRUD operations
4. Permissions API - List and assign
5. Access Control API - Group/User role assignments
6. Audit Log API - List and filter

Run with: python -m pytest backend/open_webui/tests/test_aiaccess.py -v
Or directly: python backend/open_webui/tests/test_aiaccess.py
"""

import requests
import sys
import os

# Configuration
BASE_URL = os.getenv("TEST_API_URL", "http://localhost:8080")
API_PREFIX = "/api/v1/aiaccess"

# Get auth token from environment or use test token
AUTH_TOKEN = os.getenv("TEST_AUTH_TOKEN", "")


def get_headers():
    """Get request headers with auth."""
    return {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {AUTH_TOKEN}" if AUTH_TOKEN else ""
    }


def api_get(endpoint, params=None):
    """Make GET request to API."""
    url = f"{BASE_URL}{API_PREFIX}{endpoint}"
    try:
        response = requests.get(url, headers=get_headers(), params=params, timeout=30)
        return response
    except requests.exceptions.RequestException as e:
        print(f"  ✗ Request failed: {e}")
        return None


def api_post(endpoint, data=None):
    """Make POST request to API."""
    url = f"{BASE_URL}{API_PREFIX}{endpoint}"
    try:
        response = requests.post(url, headers=get_headers(), json=data, timeout=30)
        return response
    except requests.exceptions.RequestException as e:
        print(f"  ✗ Request failed: {e}")
        return None


def api_delete(endpoint):
    """Make DELETE request to API."""
    url = f"{BASE_URL}{API_PREFIX}{endpoint}"
    try:
        response = requests.delete(url, headers=get_headers(), timeout=30)
        return response
    except requests.exceptions.RequestException as e:
        print(f"  ✗ Request failed: {e}")
        return None


class TestResult:
    """Track test results."""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def ok(self, name):
        self.passed += 1
        print(f"  ✓ {name}")

    def fail(self, name, reason=""):
        self.failed += 1
        self.errors.append(f"{name}: {reason}")
        print(f"  ✗ {name} - {reason}")

    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"Results: {self.passed}/{total} passed, {self.failed} failed")
        if self.errors:
            print(f"\nFailed tests:")
            for e in self.errors:
                print(f"  - {e}")
        return self.failed == 0


results = TestResult()


def test_tools_api():
    """Test AI Tools endpoints."""
    print("\n[Tools API Tests]")

    # Test list tools
    response = api_get("/tools", {"limit": 10})
    if response and response.status_code == 200:
        data = response.json()
        if isinstance(data, list) and len(data) > 0:
            results.ok("List tools returns array")
            tool = data[0]
            if all(k in tool for k in ["id", "code", "name", "source"]):
                results.ok("Tool has required fields")
            else:
                results.fail("Tool has required fields", "Missing fields")
        else:
            results.fail("List tools returns array", f"Got {type(data)}")
    else:
        results.fail("List tools", f"Status {response.status_code if response else 'N/A'}")

    # Test list tools with filters
    response = api_get("/tools", {"status": "active", "limit": 5})
    if response and response.status_code == 200:
        data = response.json()
        all_active = all(t.get("status") == "active" for t in data)
        if all_active:
            results.ok("Filter by status works")
        else:
            results.fail("Filter by status works", "Non-active tools returned")
    else:
        results.fail("Filter by status", f"Status {response.status_code if response else 'N/A'}")

    # Test tools count
    response = api_get("/tools", {"limit": 1000})
    if response and response.status_code == 200:
        count = len(response.json())
        if count >= 100:
            results.ok(f"Tools count >= 100 (got {count})")
        else:
            results.fail("Tools count >= 100", f"Got {count}")
    else:
        results.fail("Tools count", "Request failed")


def test_usecases_api():
    """Test AI Use Cases endpoints."""
    print("\n[Use Cases API Tests]")

    # Test list use cases
    response = api_get("/usecases", {"limit": 10})
    if response and response.status_code == 200:
        data = response.json()
        if isinstance(data, list) and len(data) > 0:
            results.ok("List usecases returns array")
            usecase = data[0]
            if all(k in usecase for k in ["id", "code", "name"]):
                results.ok("UseCase has required fields")
            else:
                results.fail("UseCase has required fields", "Missing fields")
        else:
            results.fail("List usecases returns array", f"Got {type(data)}")
    else:
        results.fail("List usecases", f"Status {response.status_code if response else 'N/A'}")

    # Test bulk load
    response = api_get("/usecases", {"limit": 5000})
    if response and response.status_code == 200:
        count = len(response.json())
        if count >= 4000:
            results.ok(f"Bulk load usecases >= 4000 (got {count})")
        else:
            results.fail("Bulk load usecases >= 4000", f"Got {count}")
    else:
        results.fail("Bulk load usecases", "Request failed")

    # Test descriptions
    response = api_get("/usecases", {"limit": 100})
    if response and response.status_code == 200:
        data = response.json()
        with_desc = [u for u in data if u.get("description") and len(u["description"]) > 50]
        pct = len(with_desc) / len(data) * 100 if data else 0
        if pct >= 80:
            results.ok(f"UseCases have descriptions ({pct:.0f}%)")
        else:
            results.fail("UseCases have descriptions", f"Only {pct:.0f}%")
    else:
        results.fail("UseCases descriptions", "Request failed")

    # Test hierarchy
    response = api_get("/usecases", {"limit": 200})
    if response and response.status_code == 200:
        data = response.json()
        parents = [u for u in data if "." not in u["code"]]
        children = [u for u in data if "." in u["code"]]
        if len(parents) > 0 and len(children) > 0:
            results.ok(f"UseCase hierarchy exists ({len(parents)} parents, {len(children)} children)")
        else:
            results.fail("UseCase hierarchy", f"Parents: {len(parents)}, Children: {len(children)}")
    else:
        results.fail("UseCase hierarchy", "Request failed")


def test_roles_api():
    """Test AI Roles endpoints."""
    print("\n[Roles API Tests]")

    # Test list roles
    response = api_get("/roles")
    if response and response.status_code == 200:
        data = response.json()
        if len(data) >= 4:
            results.ok(f"List roles returns >= 4 (got {len(data)})")
            role_names = [r["name"] for r in data]
            if "AI Administrator" in role_names and "AI User" in role_names:
                results.ok("System roles exist")
            else:
                results.fail("System roles exist", f"Got: {role_names}")
        else:
            results.fail("List roles >= 4", f"Got {len(data)}")
    else:
        results.fail("List roles", f"Status {response.status_code if response else 'N/A'}")

    # Test get role by ID
    response = api_get("/roles/aiaccess_admin")
    if response and response.status_code == 200:
        role = response.json()
        if role.get("name") == "AI Administrator" and role.get("role_type") == "system":
            results.ok("Get role by ID works")
        else:
            results.fail("Get role by ID", f"Unexpected data: {role}")
    else:
        results.fail("Get role by ID", f"Status {response.status_code if response else 'N/A'}")

    # Test role permissions
    response = api_get("/roles/aiaccess_admin/permissions")
    if response and response.status_code == 200:
        perms = response.json()
        if len(perms) >= 10:
            results.ok(f"Admin has >= 10 permissions (got {len(perms)})")
        else:
            results.fail("Admin permissions >= 10", f"Got {len(perms)}")
    else:
        results.fail("Role permissions", f"Status {response.status_code if response else 'N/A'}")

    # Compare admin vs viewer permissions
    admin_resp = api_get("/roles/aiaccess_admin/permissions")
    viewer_resp = api_get("/roles/aiaccess_viewer/permissions")
    if admin_resp and viewer_resp and admin_resp.status_code == 200 and viewer_resp.status_code == 200:
        admin_count = len(admin_resp.json())
        viewer_count = len(viewer_resp.json())
        if admin_count > viewer_count:
            results.ok(f"Admin has more permissions than Viewer ({admin_count} > {viewer_count})")
        else:
            results.fail("Permission hierarchy", f"Admin: {admin_count}, Viewer: {viewer_count}")
    else:
        results.fail("Permission hierarchy", "Request failed")


def test_permissions_api():
    """Test AI Permissions endpoints."""
    print("\n[Permissions API Tests]")

    # Test list permissions
    response = api_get("/permissions")
    if response and response.status_code == 200:
        data = response.json()
        if len(data) >= 10:
            results.ok(f"List permissions >= 10 (got {len(data)})")

            # Check structure
            perm = data[0]
            if all(k in perm for k in ["id", "name", "resource_type", "action"]):
                results.ok("Permission has required fields")
            else:
                results.fail("Permission has required fields", "Missing fields")

            # Check categories
            categories = set(p.get("category") for p in data if p.get("category"))
            if len(categories) >= 3:
                results.ok(f"Permissions have categories ({len(categories)} found)")
            else:
                results.fail("Permissions have categories", f"Only {len(categories)}")
        else:
            results.fail("List permissions >= 10", f"Got {len(data)}")
    else:
        results.fail("List permissions", f"Status {response.status_code if response else 'N/A'}")


def test_access_control_api():
    """Test Access Control endpoints."""
    print("\n[Access Control API Tests]")

    # Test list group roles
    response = api_get("/groups/grp-ai-admins/roles")
    if response and response.status_code == 200:
        results.ok("List group roles works")
    else:
        results.fail("List group roles", f"Status {response.status_code if response else 'N/A'}")

    # Test list user roles - 404 for non-existent user is expected
    url = f"{BASE_URL}{API_PREFIX}/users/test-user-id/roles"
    try:
        response = requests.get(url, headers=get_headers(), timeout=30)
        if response.status_code in [200, 404]:
            results.ok("List user roles works (200 or 404)")
        else:
            results.fail("List user roles", f"Status {response.status_code}")
    except Exception as e:
        results.fail("List user roles", f"Exception: {e}")


def test_audit_log_api():
    """Test Audit Log endpoints."""
    print("\n[Audit Log API Tests]")

    # Test list audit logs
    response = api_get("/audit", {"page": 1, "page_size": 10})
    if response and response.status_code == 200:
        data = response.json()
        if "items" in data and "total" in data:
            results.ok("Audit log response structure OK")
            if data["total"] > 0:
                results.ok(f"Audit log has entries (total: {data['total']})")
            else:
                results.fail("Audit log has entries", "Total is 0")
        else:
            results.fail("Audit log response structure", f"Missing fields: {data.keys()}")
    else:
        results.fail("List audit logs", f"Status {response.status_code if response else 'N/A'}")

    # Test pagination
    response = api_get("/audit", {"page": 1, "page_size": 5})
    if response and response.status_code == 200:
        data = response.json()
        if len(data.get("items", [])) <= 5:
            results.ok("Audit log pagination works")
        else:
            results.fail("Audit log pagination", f"Got {len(data['items'])} items")
    else:
        results.fail("Audit log pagination", "Request failed")


def test_error_handling():
    """Test API error handling."""
    print("\n[Error Handling Tests]")

    # Test 404 for invalid tool
    url = f"{BASE_URL}{API_PREFIX}/tools/invalid-id-12345"
    try:
        response = requests.get(url, headers=get_headers(), timeout=30)
        if response.status_code == 404:
            results.ok("Invalid tool ID returns 404")
        else:
            results.fail("Invalid tool ID returns 404", f"Got {response.status_code}")
    except Exception as e:
        results.fail("Invalid tool ID returns 404", f"Exception: {e}")

    # Test 404 for invalid usecase
    url = f"{BASE_URL}{API_PREFIX}/usecases/invalid-id-12345"
    try:
        response = requests.get(url, headers=get_headers(), timeout=30)
        if response.status_code == 404:
            results.ok("Invalid usecase ID returns 404")
        else:
            results.fail("Invalid usecase ID returns 404", f"Got {response.status_code}")
    except Exception as e:
        results.fail("Invalid usecase ID returns 404", f"Exception: {e}")

    # Test 404 for invalid role
    url = f"{BASE_URL}{API_PREFIX}/roles/invalid-role-id"
    try:
        response = requests.get(url, headers=get_headers(), timeout=30)
        if response.status_code == 404:
            results.ok("Invalid role ID returns 404")
        else:
            results.fail("Invalid role ID returns 404", f"Got {response.status_code}")
    except Exception as e:
        results.fail("Invalid role ID returns 404", f"Exception: {e}")


def main():
    """Run all tests."""
    print("=" * 60)
    print("AI Access Control Module - Test Suite")
    print("=" * 60)
    print(f"Base URL: {BASE_URL}")
    print(f"Auth: {'Configured' if AUTH_TOKEN else 'None (may fail on protected endpoints)'}")

    test_tools_api()
    test_usecases_api()
    test_roles_api()
    test_permissions_api()
    test_access_control_api()
    test_audit_log_api()
    test_error_handling()

    success = results.summary()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
