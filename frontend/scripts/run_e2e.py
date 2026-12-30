"""Run Playwright against real isolated FastAPI, PostgreSQL and worker processes."""

import argparse
import json
import os
import secrets
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from uuid import uuid4

import jwt
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.db_safety import test_url, verify_test_connection


def wait_http(url, process):
    for _ in range(80):
        if process.poll() is not None:
            raise RuntimeError(f"Service exited before becoming ready: {url}")
        try:
            with urllib.request.urlopen(url, timeout=2) as result:
                if result.status == 200:
                    return
        except OSError:
            time.sleep(0.4)
    raise RuntimeError(f"Service did not become ready: {url}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", action="store_true")
    parser.add_argument("--regression", action="store_true", help="Run the backend regression after Playwright")
    args = parser.parse_args()
    database = os.environ.get("TEST_DATABASE_URL")
    if not database:
        raise SystemExit("Set TEST_DATABASE_URL to an isolated PostgreSQL test database first.")
    url = test_url()
    if url.get_backend_name() != "postgresql":
        raise SystemExit("Browser integration requires PostgreSQL.")
    schema = "phase5_" + uuid4().hex
    engine = create_engine(url)
    with engine.begin() as db:
        verify_test_connection(db)
        db.execute(text(f'CREATE SCHEMA "{schema}"'))
    options = str(url.query.get("options", ""))
    isolated = url.update_query_dict({"options": f"{options} -csearch_path={schema}".strip()})
    secret = secrets.token_urlsafe(48)
    env = {**os.environ, "DATABASE_URL": isolated.render_as_string(hide_password=False), "JWT_SECRET": secret,
           "DATABASE_SCHEMA": "", "RESEARCH_SYSTEM_ID": "",
           "ARENA_ENABLE_MOCK": "true", "ARENA_ALLOW_LIVE": "false", "AI_CREDITS_APPROVED_MODELS": "[]",
           "EVALUATOR_ENABLE_MOCK": "true",
           "EVALUATOR_ALLOW_LIVE": "false", "BLINDSPOT_API_ORIGIN": "http://127.0.0.1:8100",
           "BLINDSPOT_WEB_ORIGIN": "http://127.0.0.1:3100", "BLINDSPOT_SECURE_COOKIES": "false",
           "BLINDSPOT_E2E_WEB": "http://127.0.0.1:3100",
           "BLINDSPOT_E2E_EXPIRED_TOKEN": jwt.encode({"sub": "expired-fixture", "iat": 1, "exp": 2,
                                                     "iss": "blindspot", "aud": "blindspot-api"}, secret, algorithm="HS256")}
    if args.screenshots:
        env["BLINDSPOT_E2E_SHOTS"] = str(ROOT / "evals/phase5-screenshots")
    processes = []
    logs = []
    log_dir = ROOT / "frontend/.e2e-logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    def launch(name, command, directory):
        log = (log_dir / (name + ".log")).open("w", encoding="utf-8")
        logs.append(log)
        proc = subprocess.Popen(command, cwd=ROOT / directory, env=env, stdout=log, stderr=subprocess.STDOUT)
        processes.append(proc)
        return proc

    try:
        for args_ in (["upgrade", "head"], ["check"]):
            subprocess.run([sys.executable, "-m", "alembic", *args_], cwd=ROOT / "backend", env=env, check=True)
        seeded = subprocess.check_output([sys.executable, "-m", "scripts.seed_frontend_e2e"],
                                           cwd=ROOT / "backend", env=env, text=True)
        env["BLINDSPOT_E2E_FIXTURE"] = json.dumps(json.loads(seeded.splitlines()[-1]))
        api = launch("api", [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8100"], "backend")
        wait_http(env["BLINDSPOT_API_ORIGIN"] + "/ready", api)
        launch("arena", [sys.executable, "-m", "scripts.arena_worker"], "backend")
        launch("evaluation", [sys.executable, "-m", "scripts.evaluation_worker"], "backend")
        frontend = launch("frontend", ["node", "node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", "3100"], "frontend")
        wait_http(env["BLINDSPOT_WEB_ORIGIN"] + "/login", frontend)
        subprocess.run(["node", "node_modules/@playwright/test/cli.js", "test"],
                       cwd=ROOT / "frontend", env=env, check=True)
    finally:
        for proc in reversed(processes):
            proc.terminate()
        for proc in processes:
            proc.wait(timeout=15)
        for log in logs:
            log.close()
        with engine.begin() as db:
            verify_test_connection(db)
            db.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()
    if args.regression:
        subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT / "backend",
                       env={**os.environ, "TEST_DATABASE_URL": database}, check=True)


if __name__ == "__main__":
    main()
