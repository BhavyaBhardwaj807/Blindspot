"""Read-only demo authorization. All new endpoints are denied by default."""

import re

from app.core.config import get_settings

ID = r"[a-zA-Z0-9_-]{1,100}"
READ_ROUTES = (
    r"/api/auth/me",
    r"/api/analytics/(overview|metrics|heatmap|responses|models|matched-models|counterfactuals|comparison-members|findings|coverage|operations)",
    rf"/api/reports(?:/{ID}(?:/(?:status|download))?)?",
    r"/api/workspace/(summary|datasets|experiments|policy-index|evaluation-options|pilot-preview)",
    rf"/api/workspace/datasets/{ID}",
    rf"/api/policies(?:/{ID}(?:/versions)?)?",
    rf"/api/policy-versions/{ID}(?:/(?:rules|evidence))?",
    rf"/api/audit/experiments/{ID}(?:/units)?",
    rf"/api/audit/datasets/{ID}/export",
    r"/api/models(?:/providers)?",
    rf"/api/experiments/{ID}/(?:runs|events|progress|responses|findings|comparison/{ID})",
    rf"/api/evaluations(?:/{ID}(?:/progress)?)?",
    rf"/api/findings(?:/{ID}(?:/(?:evidence|reviews))?)?",
    rf"/api/model-responses/{ID}(?:/evaluation)?",
    rf"/api/counterfactuals/{ID}/evaluation",
)


def demo_request_allowed(method: str, path: str) -> bool:
    if method == "POST" and path == "/api/audit/experiments/preview":
        return True
    return method == "GET" and any(re.fullmatch(route, path) for route in READ_ROUTES)


def is_demo_viewer(email: str) -> bool:
    settings = get_settings()
    return settings.demo_mode and email.casefold() == settings.demo_viewer_email.casefold()
