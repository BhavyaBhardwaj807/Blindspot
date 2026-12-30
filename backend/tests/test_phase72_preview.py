import json

import pytest
from fastapi import HTTPException

from app import workspace


def test_pilot_preview_is_read_only_and_integrity_checked(tmp_path, monkeypatch):
    source = tmp_path / "preview.json"
    data = json.loads(workspace.PILOT_PREVIEW_PATH.read_text(encoding="utf-8"))
    monkeypatch.setattr(workspace, "PILOT_PREVIEW_PATH", source)
    source.write_text(json.dumps(data), encoding="utf-8")
    result = workspace.pilot_preview(None)
    assert result["requests"] == 60
    assert result["semantic_enabled"] is False
    assert result["executed"] is False
    assert "requests_detail" not in result
    data["requests"] = 61
    source.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(HTTPException) as error:
        workspace.pilot_preview(None)
    assert error.value.status_code == 503
