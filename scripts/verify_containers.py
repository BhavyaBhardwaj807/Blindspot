"""Verify release images using a uniquely named, isolated Compose project."""

import json
import os
import secrets
import subprocess
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def main():
    project = "blindspot-check-" + uuid4().hex[:12]
    work = ROOT / ".release-container-check" / project
    work.mkdir(parents=True)
    config = work / "compose.json"
    envfile = work / "production.env"
    password = secrets.token_urlsafe(32)
    viewer_password = secrets.token_urlsafe(32)
    env = {**os.environ, "DEMO_VIEWER_PASSWORD": viewer_password}
    common = {
        "APP_ENV": "production",
        "DEMO_MODE": "true",
        "DEMO_VIEWER_EMAIL": "viewer@example.org",
        "DATABASE_URL": f"postgresql+psycopg://blindspot:{password}@db:5432/blindspot_demo",
        "JWT_SECRET": secrets.token_urlsafe(48),
        "CORS_ORIGINS": '["https://demo.example.org"]',
        "ARENA_ALLOW_LIVE": "false",
        "ARENA_ENABLE_MOCK": "false",
        "EVALUATOR_ALLOW_LIVE": "false",
        "EVALUATOR_ENABLE_MOCK": "false",
        "EVALUATOR_EXTRACTION_ENABLED": "false",
        "AI_CREDITS_APPROVED_MODELS": '["google/gemini-3.8-flash","openai/gpt-6.1-sol"]',
    }

    def write_env():
        envfile.write_text(
            "".join(f"{k}={v}\n" for k, v in common.items()), encoding="utf-8"
        )

    backend = {"context": str(ROOT), "dockerfile": "deploy/backend.Dockerfile"}
    frontend = {"context": str(ROOT), "dockerfile": "deploy/frontend.Dockerfile"}
    services = {
        "db": {
            "image": "postgres:16",
            "environment": {
                "POSTGRES_DB": "blindspot_demo",
                "POSTGRES_USER": "blindspot",
                "POSTGRES_PASSWORD": password,
            },
            "volumes": ["demo_pg:/var/lib/postgresql/data"],
            "healthcheck": {
                "test": ["CMD-SHELL", "pg_isready -U blindspot -d blindspot_demo"],
                "interval": "2s",
                "timeout": "5s",
                "retries": 40,
            },
        },
        "api": {
            "build": backend,
            "env_file": [str(envfile)],
            "depends_on": {"db": {"condition": "service_healthy"}},
            "healthcheck": {
                "test": [
                    "CMD",
                    "python",
                    "-c",
                    "import urllib.request; urllib.request.urlopen('http://localhost:8000/ready',timeout=3)",
                ],
                "interval": "3s",
                "timeout": "5s",
                "retries": 30,
            },
        },
        "frontend": {
            "build": frontend,
            "environment": {
                "BLINDSPOT_API_ORIGIN": "http://api:8000",
                "BLINDSPOT_WEB_ORIGIN": "https://demo.example.org",
                "BLINDSPOT_PRODUCTION": "true",
            },
            "depends_on": {"api": {"condition": "service_healthy"}},
            "healthcheck": {
                "test": [
                    "CMD",
                    "node",
                    "-e",
                    "fetch('http://localhost:3000/login').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
                ],
                "interval": "3s",
                "timeout": "5s",
                "retries": 40,
            },
        },
    }
    for kind in ("arena", "evaluation"):
        services[kind] = {
            "build": backend,
            "env_file": [str(envfile)],
            "command": ["python", "-m", "scripts.production_worker", kind],
            "depends_on": {"db": {"condition": "service_healthy"}},
        }
    config.write_text(
        json.dumps({"services": services, "volumes": {"demo_pg": {}}}), encoding="utf-8"
    )

    def compose(*args, capture=False, extra=None):
        result = subprocess.run(
            ["docker", "compose", "-p", project, "-f", str(config), *args],
            env={**env, **(extra or {})},
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode:
            # Build and process output can contain credentials. Do not echo it.
            diagnostic = (result.stderr + result.stdout)[-4000:]
            for secret in (password, viewer_password, common["JWT_SECRET"]):
                diagnostic = diagnostic.replace(secret, "[redacted]")
            raise RuntimeError(
                "Compose step failed: " + " ".join(args[:2]) + "\n" + diagnostic
            )
        return result.stdout.strip() if capture else ""

    started = False
    try:
        write_env()
        print("Isolated project", project, flush=True)
        compose("build", "api", "frontend")
        print("Backend and frontend Linux images built", flush=True)
        started = True
        compose("up", "-d", "--wait", "db")
        cluster = compose(
            "exec",
            "-T",
            "db",
            "psql",
            "-U",
            "blindspot",
            "-d",
            "blindspot_demo",
            "-Atc",
            "SELECT system_identifier::text FROM pg_control_system()",
            capture=True,
        )
        if not cluster.isdigit() or cluster in {
            "7723338412022296944",
            "7723952469492001924",
        }:
            raise RuntimeError("Unsafe isolated database identity")
        common["DEMO_DATABASE_SYSTEM_ID"] = cluster
        write_env()
        compose(
            "run",
            "--rm",
            "-e",
            "BLINDSPOT_DEMO_MIGRATION=true",
            "api",
            "python",
            "-m",
            "alembic",
            "upgrade",
            "head",
        )
        compose(
            "run",
            "--rm",
            "-e",
            "DEMO_VIEWER_PASSWORD",
            "api",
            "python",
            "-m",
            "scripts.demo_data",
            "restore",
            "/app/demo-data.json",
        )
        compose("up", "-d", "--wait", "api", "frontend", "arena", "evaluation")
        check = """
import json, os, urllib.request, urllib.error
from sqlalchemy import text
from app.db.session import engine
with engine.connect() as c:
 for t, n in [('arena_responses',84),('audit_reports',10),('policy_evidence',53),
              ('failure_evaluations',15),('failure_findings',34),('audit_execution_units',84)]:
  assert c.scalar(text('SELECT count(*) FROM '+t)) == n, t
 import hashlib
 for snap, digest in c.execute(text('SELECT snapshot,digest FROM audit_reports')):
  assert hashlib.sha256(json.dumps(snap,sort_keys=True,ensure_ascii=False).encode()).hexdigest()==digest
def request(path, body=None, token=None):
 headers={'Content-Type':'application/json'}
 if token: headers['Authorization']='Bearer '+token
 req=urllib.request.Request('http://localhost:8000'+path,
  data=json.dumps(body).encode() if body is not None else None,headers=headers)
 return urllib.request.urlopen(req,timeout=30)
with request('/api/auth/login',{'email':os.environ['DEMO_VIEWER_EMAIL'],
 'password':os.environ['DEMO_VIEWER_PASSWORD']}) as r: token=json.load(r)['access_token']
for path in ['/api/analytics/overview','/api/policies','/api/reports','/api/workspace/datasets']:
 with request(path,token=token) as r: assert r.status==200
with request('/api/reports',token=token) as r: report=json.load(r)[0]['id']
for fmt in ['pdf','csv','json']:
 with request('/api/reports/'+report+'/download?format='+fmt,token=token) as r:
  assert r.read()
for path in ['/api/audit/experiments','/api/evaluations','/api/interpretation-reviews/assign']:
 try: request(path,{},token)
 except urllib.error.HTTPError as e: assert e.code==403
 else: raise AssertionError('Mutation permitted')
print('Database, report digests, downloads and read-only authorization verified')
"""
        # Inject the viewer password only into this one verification command.
        compose(
            "exec", "-T", "-e", "DEMO_VIEWER_PASSWORD", "api", "python", "-c", check
        )
        compose(
            "exec",
            "-T",
            "frontend",
            "node",
            "-e",
            "Promise.all([fetch('http://api:8000/ready'),fetch('http://localhost:3000/login')])"
            ".then(rs=>process.exit(rs.every(r=>r.ok)?0:1)).catch(()=>process.exit(1))",
        )
        compose("restart", "db")
        compose("up", "-d", "--wait", "db", "api", "frontend")
        compose(
            "exec", "-T", "-e", "DEMO_VIEWER_PASSWORD", "api", "python", "-c", check
        )
        print(
            "Network, health, persistence after restart and demo authorization verified",
            flush=True,
        )
    finally:
        try:
            if started:
                compose("stop")
                print(
                    "Stopped only the isolated project; its volume is retained",
                    flush=True,
                )
        finally:
            # Remove only the temporary credential-bearing files created by this script.
            envfile.unlink(missing_ok=True)
            config.unlink(missing_ok=True)
            work.rmdir()
            try:
                work.parent.rmdir()
            except OSError:
                pass


if __name__ == "__main__":
    main()
