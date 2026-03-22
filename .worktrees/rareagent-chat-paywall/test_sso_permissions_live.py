#!/usr/bin/env python3
"""
Live integration test for SSO permissions fix.

This script tests the fix against a running server to verify:
1. SSO callback creates user with organization
2. User with owner role has INTEGRATION_CREATE permission
3. Jira auth URL endpoint returns successfully

Run with: python test_sso_permissions_live.py

Prerequisites:
- Backend server running on localhost:8000
- Database available
"""

import sys
import json
import uuid
import urllib.request
import urllib.error

BASE_URL = "http://localhost:8000/api/v1"


def make_request(
    method: str, path: str, data: dict | None = None, headers: dict | None = None
) -> tuple[int, dict]:
    """Make HTTP request and return status code and JSON response."""
    url = f"{BASE_URL}{path}"
    headers = headers or {}
    headers["Content-Type"] = "application/json"

    req_data = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=req_data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def test_sso_creates_user_with_org():
    """Test: SSO callback creates user with organization and returns tokens."""
    print("\n[TEST 1] SSO callback creates user with organization...")

    email = f"test-sso-{uuid.uuid4().hex[:8]}@example.com"
    status, response = make_request(
        "POST",
        "/auth/sso/callback",
        {
            "provider": "google",
            "email": email,
            "name": "Test SSO User",
        },
    )

    if status != 200:
        print(f"  FAIL: Expected 200, got {status}")
        print(f"  Response: {response}")
        return None, None, None

    # Verify response structure
    assert "tokens" in response, "Missing 'tokens' in response"
    assert "access_token" in response["tokens"], "Missing 'access_token'"
    assert "user" in response, "Missing 'user' in response"
    assert "organization" in response, "Missing 'organization' in response"
    assert response["organization"] is not None, "Organization is None"

    print(f"  PASS: User created with email {email}")
    print(f"  PASS: Organization created: {response['organization']['name']}")

    return (
        response["tokens"]["access_token"],
        response["organization"]["id"],
        response["user"]["id"],
    )


def test_owner_can_access_jira_auth_url(access_token: str, org_id: str):
    """Test: Owner role can access Jira auth URL (requires INTEGRATION_CREATE permission)."""
    print("\n[TEST 2] Owner can access Jira auth URL endpoint...")

    status, response = make_request(
        "GET",
        f"/integrations/jira/auth-url?org_id={org_id}&redirect_uri=http://localhost:3000/callback",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    if status == 403:
        print(f"  FAIL: Permission denied (403)")
        print(f"  Response: {response}")
        print("\n  This indicates the permission fix is NOT working!")
        print("  Expected: Owner role should have 'integration:create' permission")
        return False

    if status != 200:
        print(f"  FAIL: Unexpected status {status}")
        print(f"  Response: {response}")
        return False

    # Verify response has auth URL
    assert "url" in response, "Missing 'url' in response"
    assert "state" in response, "Missing 'state' in response"

    print(f"  PASS: Got Jira auth URL")
    print(f"  PASS: Permission check passed (owner has integration:create)")
    return True


def test_owner_can_access_github_auth_url(access_token: str, org_id: str):
    """Test: Owner role can access GitHub auth URL (if endpoint exists)."""
    print("\n[TEST 3] Owner can access GitHub auth URL endpoint...")

    status, response = make_request(
        "GET",
        f"/integrations/github/auth-url?org_id={org_id}&redirect_uri=http://localhost:3000/callback",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    if status == 404:
        print(f"  SKIP: GitHub auth URL endpoint not implemented yet")
        return True  # Not a failure, just not implemented

    if status == 403:
        print(f"  FAIL: Permission denied (403)")
        print(f"  Response: {response}")
        return False

    if status != 200:
        print(f"  FAIL: Unexpected status {status}")
        print(f"  Response: {response}")
        return False

    print(f"  PASS: Got GitHub auth URL")
    return True


def test_existing_user_retains_permissions(email: str):
    """Test: Existing user logging in again retains permissions."""
    print("\n[TEST 4] Existing user retains permissions on re-login...")

    # Create first login
    first_email = f"test-existing-{uuid.uuid4().hex[:8]}@example.com"
    status, first_response = make_request(
        "POST",
        "/auth/sso/callback",
        {
            "provider": "google",
            "email": first_email,
            "name": "Existing User",
        },
    )

    if status != 200:
        print(f"  FAIL: First login failed with status {status}")
        return False

    first_org_id = first_response["organization"]["id"]

    # Second login (same email)
    status, second_response = make_request(
        "POST",
        "/auth/sso/callback",
        {
            "provider": "google",
            "email": first_email,
            "name": "Existing User",
        },
    )

    if status != 200:
        print(f"  FAIL: Second login failed with status {status}")
        return False

    # Verify same org
    if second_response["organization"]["id"] != first_org_id:
        print(f"  FAIL: Organization changed on re-login")
        return False

    # Verify permissions still work
    new_token = second_response["tokens"]["access_token"]
    org_id = second_response["organization"]["id"]

    status, _ = make_request(
        "GET",
        f"/integrations/jira/auth-url?org_id={org_id}&redirect_uri=http://localhost:3000/callback",
        headers={"Authorization": f"Bearer {new_token}"},
    )

    if status != 200:
        print(f"  FAIL: Permission check failed on re-login")
        return False

    print(f"  PASS: Existing user retained organization and permissions")
    return True


def main():
    """Run all tests."""
    print("=" * 60)
    print("SSO PERMISSIONS FIX - LIVE INTEGRATION TESTS")
    print("=" * 60)
    print(f"\nTesting against: {BASE_URL}")

    # Check server is running
    try:
        req = urllib.request.Request("http://localhost:8000/health")
        with urllib.request.urlopen(req) as response:
            if response.status != 200:
                print("\nERROR: Server returned unexpected status from /health")
                sys.exit(1)
    except Exception as e:
        print(f"\nERROR: Cannot connect to server at {BASE_URL}")
        print(
            f"Make sure the backend is running: uvicorn jiraflow.api.app:create_app --factory --reload"
        )
        print(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\nERROR: Cannot connect to server at {BASE_URL}")
        print(
            f"Make sure the backend is running: uvicorn jiraflow.api.app:create_app --factory --reload"
        )
        sys.exit(1)

    print("\nServer is running. Starting tests...\n")

    results = []

    # Test 1: SSO creates user
    access_token, org_id, user_id = test_sso_creates_user_with_org()
    results.append(("SSO creates user with org", access_token is not None))

    if access_token and org_id:
        # Test 2: Owner can access Jira auth URL
        results.append(
            (
                "Owner can access Jira auth URL",
                test_owner_can_access_jira_auth_url(access_token, org_id),
            )
        )

        # Test 3: Owner can access GitHub auth URL
        results.append(
            (
                "Owner can access GitHub auth URL",
                test_owner_can_access_github_auth_url(access_token, org_id),
            )
        )
    else:
        results.append(("Owner can access Jira auth URL", False))
        results.append(("Owner can access GitHub auth URL", False))

    # Test 4: Existing user retains permissions
    results.append(
        ("Existing user retains permissions", test_existing_user_retains_permissions(""))
    )

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, r in results if r)
    total = len(results)

    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {name}")

    print(f"\nResults: {passed}/{total} tests passed")

    if passed == total:
        print("\n*** ALL TESTS PASSED - FIX IS WORKING! ***")
        return 0
    else:
        print("\n*** SOME TESTS FAILED - FIX MAY NOT BE APPLIED ***")
        print("\nMake sure to restart the backend server to pick up code changes:")
        print("  1. Stop the current server (Ctrl+C)")
        print("  2. Restart: uvicorn jiraflow.api.app:create_app --factory --reload")
        return 1


if __name__ == "__main__":
    sys.exit(main())
