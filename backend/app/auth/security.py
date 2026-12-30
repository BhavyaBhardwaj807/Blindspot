from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.auth.demo import demo_request_allowed, is_demo_viewer
from app.core.config import get_settings
from app.db.models import User
from app.db.session import get_db

passwords = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


def token_for(user: User) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": user.id,
            "iat": now,
            "exp": now + timedelta(minutes=settings.jwt_minutes),
            "iss": "blindspot",
            "aud": "blindspot-api",
        },
        settings.require_secret(),
        algorithm="HS256",
    )


def current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    error = HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise error
    try:
        payload = jwt.decode(
            credentials.credentials,
            get_settings().require_secret(),
            algorithms=["HS256"],
            audience="blindspot-api",
            issuer="blindspot",
            options={"require": ["sub", "exp", "iat"]},
        )
    except jwt.InvalidTokenError as exc:
        raise error from exc
    user = db.get(User, payload["sub"])
    if user is None:
        raise error
    if get_settings().demo_mode:
        if not is_demo_viewer(user.email) or not demo_request_allowed(
            request.method, request.url.path
        ):
            raise HTTPException(403, "Demo access is read-only")
    return user


def admin(user: User = Depends(current_user)) -> User:
    if user.role != "policy_administrator":
        raise HTTPException(403, "Policy administrator role required")
    return user
