import json
import logging
import time
from collections import OrderedDict, deque
from uuid import uuid4

from starlette.responses import JSONResponse

from app.core.config import get_settings

logger = logging.getLogger("blindspot.requests")


class AuthRateLimit:
    """Bounded per-process login throttle. Configure edge limits behind a proxy."""

    def __init__(self, app):
        self.app = app
        self.attempts = OrderedDict()

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] == "http"
            and scope["method"] == "POST"
            and scope["path"] in {"/api/auth/login", "/api/auth/register"}
        ):
            key = (scope.get("client") or ("unknown",))[0]
            now = time.monotonic()
            entries = self.attempts.pop(key, deque())
            while entries and now - entries[0] >= 60:
                entries.popleft()
            self.attempts[key] = entries
            if len(self.attempts) > 4096:
                self.attempts.popitem(last=False)
            if len(entries) >= 30:
                response = JSONResponse(
                    {"error": {"code": "rate_limited", "message": "Try again later"}},
                    status_code=429,
                    headers={"Retry-After": "60"},
                )
                return await response(scope, receive, send)
            entries.append(now)
        return await self.app(scope, receive, send)


class RequestMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        request_id = str(uuid4())
        scope.setdefault("state", {})["request_id"] = request_id
        start = time.monotonic()
        status = 500
        limit = get_settings().max_request_bytes
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > limit:
                response = JSONResponse(
                    {
                        "error": {
                            "code": "request_too_large",
                            "message": "Request exceeds size limit",
                            "request_id": request_id,
                        }
                    },
                    413,
                    headers={"X-Request-ID": request_id},
                )
                return await response(scope, receive, send)
            if not message.get("more_body", False):
                break
        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        async def wrapped(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message.setdefault("headers", []).append((b"x-request-id", request_id.encode()))
            await send(message)

        try:
            await self.app(scope, replay, wrapped)
        finally:
            logger.info(
                json.dumps(
                    {
                        "request_id": request_id,
                        "method": scope["method"],
                        "status": status,
                        "duration_ms": round((time.monotonic() - start) * 1000, 2),
                    }
                )
            )
