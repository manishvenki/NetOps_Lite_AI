import json
import pytest
from httpx import AsyncClient

from app.core.redaction import redact_sensitive_text
from app.services.llm_provider import BaseLLMProvider, LLMResult, set_llm_provider


class MockSuccessLLMProvider(BaseLLMProvider):
    provider_name = "mock-llm"

    def __init__(self, payload: dict):
        self.payload = payload
        self.last_prompt = ""

    async def generate(self, system_prompt: str, user_prompt: str, expect_json: bool = False, temperature=None) -> LLMResult:
        redacted, counts = redact_sensitive_text(user_prompt)
        self.last_prompt = redacted
        return LLMResult(
            content=json.dumps(self.payload),
            provider="mock-llm",
            model="mock-gpt-test",
            redactions=counts,
            is_fallback=False,
        )


class MockUnavailableLLMProvider(BaseLLMProvider):
    provider_name = "unavailable-llm"

    async def generate(self, system_prompt: str, user_prompt: str, expect_json: bool = False, temperature=None) -> LLMResult:
        return LLMResult(
            content="",
            provider="heuristic",
            model="deterministic-rules-v1",
            redactions={},
            is_fallback=True,
            warning="Provider timed out; deterministic fallback used.",
        )


@pytest.mark.asyncio
async def test_ai_incident_triage_does_not_silently_mutate_and_redacts_secrets(
    client: AsyncClient, seeded_users
):
    create_resp = await client.post(
        "/api/incidents",
        headers=seeded_users["employee"]["headers"],
        json={
            "title": "SSO Login failure on HR portal",
            "description": "Users see 401 unauthorized with Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c and api_key=sk-1234567890abcdefghijklmnop",
            "category": "Other IT Support",
            "priority": "Low",
            "severity": "Sev-4",
            "affected_system": "HR Portal",
        },
    )
    assert create_resp.status_code == 201
    inc_id = create_resp.json()["id"]

    mock_provider = MockSuccessLLMProvider(
        {
            "suggested_category": "Account Access",
            "suggested_priority": "High",
            "suggested_severity": "Sev-2",
            "suggested_assignment_group": "Identity & Access Management",
            "summary": "SSO token validation failure preventing HR portal sign-in.",
            "troubleshooting_steps": [
                "Inspect IdP JWKS key rotation logs.",
                "Verify JWT audience and clock skew.",
                "Test clean incognito login.",
            ],
            "confidence_score": 0.91,
            "rationale": "401 unauthorized and SSO symptoms indicate Account Access failure.",
        }
    )
    set_llm_provider(mock_provider)

    analysis_resp = await client.post(
        f"/api/ai/incidents/{inc_id}/analyze",
        headers=seeded_users["support"]["headers"],
    )
    assert analysis_resp.status_code == 200
    analysis = analysis_resp.json()
    assert analysis["suggested_category"] == "Account Access"
    assert analysis["suggested_priority"] == "High"
    assert analysis["review_status"] == "pending_review"
    assert analysis["provider_used"] == "mock-llm"

    # Secrets must be redacted before reaching the LLM provider
    assert "sk-1234567890" not in mock_provider.last_prompt
    assert "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c" not in mock_provider.last_prompt

    # Ticket itself MUST NOT have been silently modified
    before_review = await client.get(
        f"/api/incidents/{inc_id}", headers=seeded_users["support"]["headers"]
    )
    assert before_review.json()["category"] == "Other IT Support"
    assert before_review.json()["priority"] == "Low"

    # Support Engineer reviews and explicitly accepts recommendations
    review_resp = await client.post(
        f"/api/ai/incidents/analyses/{analysis['id']}/review",
        headers=seeded_users["support"]["headers"],
        json={
            "decision": "accept",
            "accept_category": True,
            "accept_priority": True,
            "accept_severity": True,
            "notes": "Confirmed high impact SSO outage.",
        },
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["review_status"] == "accepted"

    after_review = await client.get(
        f"/api/incidents/{inc_id}", headers=seeded_users["support"]["headers"]
    )
    assert after_review.json()["category"] == "Account Access"
    assert after_review.json()["priority"] == "High"


@pytest.mark.asyncio
async def test_ai_fallback_on_unavailable_provider_and_evidence_based_rca(
    client: AsyncClient, seeded_users
):
    set_llm_provider(MockUnavailableLLMProvider())

    create_resp = await client.post(
        "/api/incidents",
        headers=seeded_users["support"]["headers"],
        json={
            "title": "Application worker crashing with OutOfMemoryError",
            "description": "Batch worker crashes during peak reconciliation jobs.",
            "category": "Application Errors",
            "priority": "High",
            "severity": "Sev-2",
        },
    )
    inc_id = create_resp.json()["id"]

    # Triage succeeds cleanly with deterministic fallback
    triage = await client.post(
        f"/api/ai/incidents/{inc_id}/analyze",
        headers=seeded_users["support"]["headers"],
    )
    assert triage.status_code == 200
    assert triage.json()["provider_used"] == "heuristic"

    # RCA distinguishes observed evidence from AI inference and never falsely confirms resolution
    rca_resp = await client.post(
        "/api/ai/incidents/rca",
        headers=seeded_users["support"]["headers"],
        json={"incident_id": inc_id, "include_knowledge_base": True, "include_similar_tickets": True},
    )
    assert rca_resp.status_code == 200
    rca = rca_resp.json()
    assert rca["resolution_confirmed"] is False
    assert rca["confidence_level"] in ("Low", "Medium", "High")
    assert len(rca["observed_evidence"]) >= 1
    assert len(rca["potential_root_causes"]) >= 1
    assert "not" in rca["uncertainty_notice"].lower() or "verification" in rca["potential_root_causes"][0]["distinction_note"].lower()
