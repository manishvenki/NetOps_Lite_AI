import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["service"] == "NetOps Lite AI"
    assert "dependencies" in data


@pytest.mark.asyncio
async def test_auth_lifecycle_and_refresh_revocation(client: AsyncClient, seeded_users):
    # Duplicate registration fails with 409
    dup = await client.post(
        "/api/auth/register",
        json={
            "full_name": "Duplicate",
            "email": "employee@netopslite.ai",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # Wrong password returns 401
    bad = await client.post(
        "/api/auth/login",
        json={"email": "employee@netopslite.ai", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401

    # Profile fetch works
    me = await client.get("/api/auth/me", headers=seeded_users["employee"]["headers"])
    assert me.status_code == 200
    assert me.json()["role"] == "Employee"

    # Refresh returns fresh tokens
    ref = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": seeded_users["employee"]["refresh"]},
    )
    assert ref.status_code == 200
    assert "access_token" in ref.json()

    # Logout revokes refresh token
    out = await client.post(
        "/api/auth/logout",
        headers=seeded_users["employee"]["headers"],
        json={"refresh_token": seeded_users["employee"]["refresh"]},
    )
    assert out.status_code == 200

    # Reusing revoked refresh token is rejected
    ref_again = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": seeded_users["employee"]["refresh"]},
    )
    assert ref_again.status_code == 401


@pytest.mark.asyncio
async def test_rbac_user_management_enforced_on_backend(client: AsyncClient, seeded_users):
    # Unauthenticated request rejected
    unauth = await client.get("/api/users")
    assert unauth.status_code == 401

    # Employee cannot list or create users
    emp_list = await client.get("/api/users", headers=seeded_users["employee"]["headers"])
    assert emp_list.status_code == 403

    emp_create = await client.post(
        "/api/users",
        headers=seeded_users["employee"]["headers"],
        json={
            "full_name": "Hacker",
            "email": "hacker@netopslite.ai",
            "password": "Password123!",
            "role": "Administrator",
        },
    )
    assert emp_create.status_code == 403

    # Support Engineer can list users (for assignment) but cannot create/deactivate
    sup_list = await client.get("/api/users", headers=seeded_users["support"]["headers"])
    assert sup_list.status_code == 200
    sup_create = await client.post(
        "/api/users",
        headers=seeded_users["support"]["headers"],
        json={
            "full_name": "Another",
            "email": "another@netopslite.ai",
            "password": "Password123!",
            "role": "Employee",
        },
    )
    assert sup_create.status_code == 403

    # Admin can update user roles and view audit logs
    upd = await client.patch(
        f"/api/users/{seeded_users['employee']['id']}",
        headers=seeded_users["admin"]["headers"],
        json={"department": "Corporate Finance"},
    )
    assert upd.status_code == 200
    assert upd.json()["department"] == "Corporate Finance"

    audits = await client.get("/api/users/audit-logs", headers=seeded_users["admin"]["headers"])
    assert audits.status_code == 200
    assert audits.json()["total"] >= 1
