"""Reset one existing local account using database access."""

import getpass

from pydantic import ValidationError
from sqlalchemy import select

from app.api import Credentials
from app.auth.security import passwords
from app.core.config import get_settings
from app.db.models import User
from app.db.session import SessionLocal


def main():
    if get_settings().research_system_id:
        raise SystemExit("Password reset is disabled for the recovered research database.")
    email = input("Account email: ").strip()
    password = getpass.getpass("New password (12–128 characters): ")
    if password != getpass.getpass("Repeat new password: "):
        raise SystemExit("Passwords do not match")
    try:
        credentials = Credentials(email=email, password=password)
    except ValidationError:
        raise SystemExit("Invalid email or password length") from None
    with SessionLocal.begin() as db:
        user = db.scalar(select(User).where(User.email == credentials.email).with_for_update())
        if user is None:
            raise SystemExit("Account not found")
        if input(f"Reset password for {user.email}? [y/N]: ").strip().lower() != "y":
            raise SystemExit("Cancelled")
        user.password_hash = passwords.hash(credentials.password)
    print("Password reset. You can now sign in.")


if __name__ == "__main__":
    main()
