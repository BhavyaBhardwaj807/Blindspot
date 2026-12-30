"""Scan release source and portable data without printing matched secret values."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "private_key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "provider_key": re.compile(rb"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{24,}|gh[pousr]_[A-Za-z0-9]{30,})"),
    "jwt": re.compile(rb"\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}"),
    "database_credentials": re.compile(rb"postgres(?:ql)?(?:\+psycopg)?://[^\s:/@]+:[^\s/@]+@"),
}


def main():
    paths = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT
    ).split(b"\0")
    findings = []
    scanned = 0
    for raw in set(paths):
        if not raw:
            continue
        path = ROOT / raw.decode("utf-8", errors="replace")
        if not path.is_file() or (path.name.startswith(".env") and not path.name.endswith(".example")):
            continue
        if path.stat().st_size > 20_000_000:
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        scanned += 1
        for name, pattern in PATTERNS.items():
            matches = pattern.findall(data)
            if name == "database_credentials" and str(path.relative_to(ROOT)).replace("\\", "/") in {
                "backend/.env.example", ".github/workflows/backend.yml", "README.md",
                "IMPLEMENTATION_REPORT.md", "deploy/production.env.example",
            }:
                matches = [m for m in matches if not any(
                    token in m.lower() for token in (
                        b"example", b"test", b"replace", b"password", b"blindspot", b"your",
                    )
                )]
            count = len(matches)
            if count:
                findings.append((str(path.relative_to(ROOT)), name, count))
    print("Text files scanned:", scanned)
    for path, kind, count in findings:
        print(path, kind, count)
    print("Potential matches:", len(findings))
    return bool(findings)


if __name__ == "__main__":
    raise SystemExit(main())
