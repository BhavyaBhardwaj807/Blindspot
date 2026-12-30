"""HTTP verification against an isolated restored demo database only."""

import os

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.db_safety import verify_test_connection
from app.db.session import engine
from app.main import app


def main():
    with engine.connect() as conn:
        verify_test_connection(conn)
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/login",
            json={
                "email": os.environ["DEMO_VIEWER_EMAIL"],
                "password": os.environ["DEMO_VIEWER_PASSWORD"],
            },
        )
        assert response.status_code == 200, "Demo login failed"
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        for path in (
            "/api/auth/me",
            "/api/analytics/overview",
            "/api/policies",
            "/api/reports",
            "/api/workspace/summary",
            "/api/analytics/heatmap?axis=model-language",
            "/api/analytics/models",
            "/api/analytics/coverage",
            "/api/models",
        ):
            response = client.get(path, headers=headers)
            assert response.status_code == 200, f"Read failed: {path} {response.status_code}"
        reports = client.get("/api/reports", headers=headers).json()
        assert reports, "No reports restored"
        report_id = reports[0]["id"]
        for fmt in ("json", "csv", "pdf"):
            response = client.get(
                f"/api/reports/{report_id}/download?format={fmt}", headers=headers
            )
            assert response.status_code == 200 and response.content, f"Download failed: {fmt}"
            if fmt == "pdf":
                assert response.content.startswith(b"%PDF"), "Invalid PDF"
        with engine.connect() as conn:
            dataset = conn.scalar(
                text("SELECT id FROM audit_records WHERE kind = 'dataset' LIMIT 1")
            )
        response = client.post(
            "/api/audit/experiments/preview",
            headers=headers,
            json={
                "dataset_id": dataset,
                "models": ["ai_credits:google/gemini-3.8-flash"],
                "languages": ["en", "hi", "hinglish"],
            },
        )
        assert response.status_code == 200, "Read-only preview failed"
        response = client.post(
            "/api/auth/register",
            json={
                "email": "new@example.org",
                "password": "synthetic-test-password-123",
            },
        )
        assert response.status_code == 403, "Registration was not denied"
        for path in (
            "/api/audit/experiments",
            "/api/evaluations",
            "/api/interpretation-reviews/assign",
        ):
            response = client.post(path, json={}, headers=headers)
            assert response.status_code in (403, 422), f"Mutation allowed: {path}"
    print("Isolated demo login, reads, downloads and mutation denial verified.")


if __name__ == "__main__":
    main()
