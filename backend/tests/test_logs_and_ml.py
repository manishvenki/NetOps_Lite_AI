from pathlib import Path
import pytest
from httpx import AsyncClient

from app.services.anomaly_service import LogAnomalyDetectionService

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


@pytest.mark.asyncio
async def test_log_upload_parsing_redaction_and_anomaly_detection(
    client: AsyncClient, seeded_users
):
    sample_log = (SAMPLE_DIR / "erp_billing_outage.log").read_bytes()
    resp = await client.post(
        "/api/logs/analyze",
        headers=seeded_users["support"]["headers"],
        files={"file": ("erp_billing_outage.log", sample_log, "text/plain")},
    )
    assert resp.status_code == 201
    data = resp.json()

    assert data["parsed_events"] > 15
    assert data["severity_counts"]["CRITICAL"] >= 3
    assert data["severity_counts"]["ERROR"] >= 5
    assert data["stack_trace_count"] >= 1
    assert data["error_group_count"] >= 2
    assert len(data["repeated_errors"]) >= 1
    assert data["anomaly_count"] >= 1
    assert data["anomalies"][0]["classification"] == "statistical_anomaly"

    # Verify secrets in the log were redacted
    assert data["redactions_applied"]
    for grp in data["error_groups"]:
        assert "SuperSecretPass99!" not in grp["sample_message"]
        assert "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c" not in grp["sample_message"]


@pytest.mark.asyncio
async def test_csv_log_upload_and_file_security_checks(client: AsyncClient, seeded_users):
    csv_bytes = (SAMPLE_DIR / "auth_events_sample.csv").read_bytes()
    csv_resp = await client.post(
        "/api/logs/analyze",
        headers=seeded_users["support"]["headers"],
        files={"file": ("auth_events_sample.csv", csv_bytes, "text/csv")},
    )
    assert csv_resp.status_code == 201
    assert csv_resp.json()["parsed_events"] == 14
    assert csv_resp.json()["anomaly_count"] >= 1

    # Unsupported extension rejected
    bad_ext = await client.post(
        "/api/logs/analyze",
        headers=seeded_users["support"]["headers"],
        files={"file": ("script.sh", b"#!/bin/bash\nrm -rf /", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Binary content disguised as .log rejected
    bad_bin = await client.post(
        "/api/logs/analyze",
        headers=seeded_users["support"]["headers"],
        files={"file": ("fake.log", b"abc\x00\x01\x02binary", "text/plain")},
    )
    assert bad_bin.status_code == 400


def test_isolation_forest_model_evaluation_metrics():
    svc = LogAnomalyDetectionService(model_dir="./ml_models")
    metrics = svc.evaluate_model()
    assert metrics["total_windows"] == 120
    assert metrics["labeled_anomalies"] > 0
    assert 0.0 <= metrics["precision"] <= 1.0
    assert 0.0 <= metrics["recall"] <= 1.0
    assert 0.0 <= metrics["f1_score"] <= 1.0
    # Ensure Isolation Forest achieves meaningful detection on benchmark dataset
    assert metrics["recall"] >= 0.70
    assert metrics["f1_score"] >= 0.65
