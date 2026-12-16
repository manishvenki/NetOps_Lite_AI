import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_incident_lifecycle_rbac_and_attachments(client: AsyncClient, seeded_users):
    # Employee creates an incident
    create_resp = await client.post(
        "/api/incidents",
        headers=seeded_users["employee"]["headers"],
        json={
            "title": "ERP Invoice API returning HTTP 503 timeouts",
            "description": "Finance team cannot submit monthly invoice batches due to repeated HTTP 503 timeouts.",
            "category": "Application Errors",
            "priority": "High",
            "severity": "Sev-2",
            "affected_system": "ERP Billing API",
            "error_message": "QueuePool limit of size 20 overflow 10 reached",
            "tags": ["erp", "503"],
        },
    )
    assert create_resp.status_code == 201
    inc = create_resp.json()
    inc_id = inc["id"]
    assert inc["ticket_ref"].startswith("INC-")
    assert inc["status"] == "Open"

    # Employee cannot change status or assign ticket
    emp_patch = await client.patch(
        f"/api/incidents/{inc_id}",
        headers=seeded_users["employee"]["headers"],
        json={"status": "Resolved"},
    )
    assert emp_patch.status_code == 403

    # Employee cannot post internal notes
    emp_internal = await client.post(
        f"/api/incidents/{inc_id}/comments",
        headers=seeded_users["employee"]["headers"],
        json={"body": "Trying internal note", "is_internal": True},
    )
    assert emp_internal.status_code == 403

    # Support Engineer assigns themselves, updates status, and posts an internal note
    sup_patch = await client.patch(
        f"/api/incidents/{inc_id}",
        headers=seeded_users["support"]["headers"],
        json={
            "assignee_id": seeded_users["support"]["id"],
            "status": "In Progress",
        },
    )
    assert sup_patch.status_code == 200
    assert sup_patch.json()["status"] == "In Progress"
    assert sup_patch.json()["assignee_id"] == seeded_users["support"]["id"]

    await client.post(
        f"/api/incidents/{inc_id}/comments",
        headers=seeded_users["support"]["headers"],
        json={"body": "Public update: investigating connection pool.", "is_internal": False},
    )
    await client.post(
        f"/api/incidents/{inc_id}/comments",
        headers=seeded_users["support"]["headers"],
        json={"body": "Internal escalation note for SRE only.", "is_internal": True},
    )

    # Employee sees only public comments, Support sees both
    emp_detail = await client.get(
        f"/api/incidents/{inc_id}", headers=seeded_users["employee"]["headers"]
    )
    assert emp_detail.status_code == 200
    assert len(emp_detail.json()["comments"]) == 1
    assert emp_detail.json()["comments"][0]["is_internal"] is False

    sup_detail = await client.get(
        f"/api/incidents/{inc_id}", headers=seeded_users["support"]["headers"]
    )
    assert sup_detail.status_code == 200
    assert len(sup_detail.json()["comments"]) == 2

    # Attachment upload security: reject .exe, accept .log
    bad_upload = await client.post(
        f"/api/incidents/{inc_id}/attachments",
        headers=seeded_users["employee"]["headers"],
        files={"file": ("payload.exe", b"MZ-fake-binary", "application/octet-stream")},
    )
    assert bad_upload.status_code == 400

    good_upload = await client.post(
        f"/api/incidents/{inc_id}/attachments",
        headers=seeded_users["employee"]["headers"],
        files={"file": ("error_trace.log", b"2026-12-16T10:00:00Z ERROR timeout", "text/plain")},
    )
    assert good_upload.status_code == 201
    att_id = good_upload.json()["id"]

    # Download attachment works for authorized user
    dl = await client.get(
        f"/api/incidents/{inc_id}/attachments/{att_id}",
        headers=seeded_users["employee"]["headers"],
    )
    assert dl.status_code == 200
    assert b"ERROR timeout" in dl.content

    # Search and pagination
    search_resp = await client.get(
        "/api/incidents?search=Invoice&priority=High&page=1&page_size=10",
        headers=seeded_users["support"]["headers"],
    )
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1
