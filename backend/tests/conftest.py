import os

os.environ.setdefault("JWT_SECRET", "test-only-secret-with-at-least-32-characters")
if os.environ.get("TEST_DATABASE_URL"):
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
