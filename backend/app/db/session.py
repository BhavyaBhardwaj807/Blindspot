import re

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings
from app.core.db_safety import PROTECTED_CLUSTER_IDS, RESEARCH_SCHEMA


class Base(DeclarativeBase):
    pass


settings = get_settings()
schema = settings.database_schema
if schema and not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", schema):
    raise RuntimeError("Invalid database schema")
if settings.research_system_id and schema != RESEARCH_SCHEMA:
    raise RuntimeError("Research database requires the exact historical schema")

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    connect_args={"options": f"-csearch_path={schema}"} if schema else {},
    hide_parameters=True,
)


@event.listens_for(engine, "connect")
def verify_research_connection(connection, _record):
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT current_database(), current_schema(), system_identifier::text "
            "FROM pg_catalog.pg_control_system()"
        )
        database, actual_schema, system_id = cursor.fetchone()
        if settings.app_env == "production" and (
            system_id in PROTECTED_CLUSTER_IDS
            or not settings.demo_database_system_id
            or system_id != settings.demo_database_system_id
            or database != "blindspot_demo"
            or actual_schema != "public"
        ):
            raise RuntimeError("Production demo database identity mismatch")
        if system_id == "7723338412022296944" and not settings.research_system_id:
            raise RuntimeError("Research cluster requires explicit identity configuration")
        if settings.research_system_id:
            cursor.execute("SELECT to_regclass(%s) IS NOT NULL", (f"{schema}.users",))
            present = cursor.fetchone()[0]
            if (database, actual_schema, system_id) != (
                "postgres",
                schema,
                settings.research_system_id,
            ) or not present:
                raise RuntimeError("Research database identity or schema mismatch")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as session:
        yield session
