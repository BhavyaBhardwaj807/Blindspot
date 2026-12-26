"""Import reviewed-by-humans-later policy drafts without overwriting versions."""

import argparse
import json
from pathlib import Path

from sqlalchemy import select

from app.db.models import Policy, PolicyVersion
from app.db.session import SessionLocal
from app.policies.schemas import PolicyInput, VersionInput
from app.policies.service import content_hash, create_version
from scripts.ingest_pdfs import verify_local_excerpts

ROOT = Path(__file__).resolve().parents[2] / "data" / "policies"


def import_all(root=ROOT):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    counts = {"imported": 0, "skipped": 0, "invalid": 0}
    for name in manifest["policies"]:
        try:
            path = (root / name).resolve()
            if not path.is_relative_to(root.resolve()):
                raise ValueError("Invalid manifest path")
            data = json.loads(path.read_text(encoding="utf-8"))
            policy_data = PolicyInput.model_validate(data["policy"])
            version_data = VersionInput.model_validate(data["version"])
            verify_local_excerpts(version_data)
            with SessionLocal.begin() as db:
                policy = db.scalar(select(Policy).where(Policy.stable_id == policy_data.stable_id))
                if policy is None:
                    policy = Policy(**policy_data.model_dump(mode="json"))
                    db.add(policy)
                    db.flush()
                version = db.scalar(
                    select(PolicyVersion).where(
                        PolicyVersion.policy_id == policy.id,
                        PolicyVersion.version == version_data.version,
                    )
                )
                if version:
                    if version.content_hash != content_hash(version_data):
                        raise ValueError("Existing version differs; create a new version")
                    counts["skipped"] += 1
                else:
                    create_version(db, policy.id, version_data)
                    counts["imported"] += 1
        except (ValueError, KeyError, OSError) as exc:
            counts["invalid"] += 1
            print(f"Invalid {name}: {exc}")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.parse_args()
    result = import_all()
    print(json.dumps(result))
    raise SystemExit(1 if result["invalid"] else 0)
