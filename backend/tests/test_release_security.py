import pytest
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from app.auth.demo import demo_request_allowed
from app.core.config import Settings
from app.core.middleware import AuthRateLimit


def test_demo_is_default_deny():
    assert demo_request_allowed("GET", "/api/analytics/overview")
    assert demo_request_allowed("POST", "/api/audit/experiments/preview")
    for method, path in (
        ("POST", "/api/experiments/abc/start"),
        ("POST", "/api/findings/abc/review"),
        ("POST", "/api/policies"),
        ("GET", "/api/admin/users"),
        ("GET", "/api/reports/../../users"),
    ):
        assert not demo_request_allowed(method, path)


def test_production_rejects_unsafe_configuration():
    base = dict(
        app_env="production",
        demo_mode=True,
        demo_viewer_email="viewer@example.org",
        demo_database_system_id="12345",
        database_url="postgresql+psycopg://db/blindspot_demo",
        jwt_secret="a" * 40,
        cors_origins=["https://demo.example.org"],
    )
    Settings(_env_file=None, **base).validate_deployment()
    for change in (
        {"demo_mode": False},
        {"demo_database_system_id": ""},
        {"cors_origins": ["*"]},
        {"jwt_secret": "replace_" + "x" * 40},
    ):
        with pytest.raises(RuntimeError):
            Settings(_env_file=None, **{**base, **change}).validate_deployment()


def test_login_throttle():
    async def login(request):
        return PlainTextResponse("ok")

    app = AuthRateLimit(Starlette(routes=[Route("/api/auth/login", login, methods=["POST"])]))
    with TestClient(app) as client:
        for _ in range(30):
            assert client.post("/api/auth/login").status_code == 200
        assert client.post("/api/auth/login").status_code == 429
