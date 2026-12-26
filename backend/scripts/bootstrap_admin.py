"""Create a local administrator interactively. Never uses default credentials."""

import getpass

from sqlalchemy import select

from app.api import Credentials
from app.auth.security import passwords
from app.db.models import User
from app.db.session import SessionLocal


def main():
    email = input("Administrator email: ")
    password = getpass.getpass("Password (12+ characters): ")
    if password != getpass.getpass("Repeat password: "):
        raise SystemExit("Passwords do not match")
    data = Credentials(email=email, password=password)
    with SessionLocal.begin() as db:
        if db.scalar(select(User).where(User.email == data.email)):
            raise SystemExit("Account already exists; no role changes made")
        db.add(
            User(
                email=data.email,
                password_hash=passwords.hash(password),
                role="policy_administrator",
            )
        )
    print("Administrator created")


if __name__ == "__main__":
    main()
