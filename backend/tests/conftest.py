import os
import sys

import pytest
from sqlalchemy import create_engine

from app.core.db_safety import test_url, verify_test_connection

os.environ.setdefault("JWT_SECRET", "test-only-secret-with-at-least-32-characters")
os.environ["DATABASE_SCHEMA"] = ""
os.environ["RESEARCH_SYSTEM_ID"] = ""
if os.environ.get("TEST_DATABASE_URL"):
    url = test_url()
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            verify_test_connection(connection)
    finally:
        engine.dispose()
    os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
else:
    # Unit tests must never inherit the application's research connection.
    os.environ["DATABASE_URL"] = "postgresql+psycopg://127.0.0.1:1/disabled_tests"


@pytest.fixture(autouse=True)
def reset_auth_throttle():
    # TestClient shares a session-scoped application. Isolate throttle windows per test.
    module = sys.modules.get("app.main")
    if module:
        from app.core.middleware import AuthRateLimit

        middleware = module.app.middleware_stack
        while middleware is not None:
            if isinstance(middleware, AuthRateLimit):
                middleware.attempts.clear()
            middleware = getattr(middleware, "app", None)
    yield
