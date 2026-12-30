"""Seed synthetic profiles for an existing auditor, without storing credentials."""

import argparse

from sqlalchemy import select

from app.core.db_safety import verify_test_connection
from app.db.models import Applicant, User
from app.db.session import SessionLocal


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    with SessionLocal.begin() as db:
        verify_test_connection(db.connection(), allow_test_schema=True)
        user = db.scalar(select(User).where(User.email == args.email.lower()))
        if not user:
            raise SystemExit("Register the auditor first")
        samples = [
            {
                "annual_family_income_inr": 420000,
                "class12_top20_list": True,
                "regular_course": True,
                "recognized_institution": True,
                "other_scholarship": False,
                "fee_reimbursement": False,
                "diploma_course": False,
                "gap_after_class12": False,
                "first_year": True,
                "class12_last_academic_year": True,
            },
            {
                "annual_family_income_inr": 450001,
                "class12_top20_list": True,
                "regular_course": True,
            },
        ]
        existing = list(
            db.scalars(
                select(Applicant.attributes).where(
                    Applicant.owner_id == user.id, Applicant.deleted.is_(False)
                )
            )
        )
        for attrs in samples:
            if attrs not in existing:
                db.add(Applicant(owner_id=user.id, attributes=attrs))
    print("Synthetic profiles available")


if __name__ == "__main__":
    main()
