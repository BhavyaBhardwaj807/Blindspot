from alembic import context

from app.core.config import get_settings
from app.core.db_safety import (
    reject_protected_migrations,
    verify_demo_migration,
    verify_test_connection,
)
from app.db import models  # noqa: F401
from app.db.session import Base, engine

target_metadata = Base.metadata

if context.is_offline_mode():
    context.configure(url=engine.url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        reject_protected_migrations(connection)
        # Migration commands, including downgrades, require an identified
        # disposable database. The research cluster is never a migration target.
        if not verify_demo_migration(connection):
            verify_test_connection(connection, allow_test_schema=True)
        # The identity query starts a SQLAlchemy transaction. End it before
        # Alembic establishes its own transactional DDL boundary.
        connection.commit()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=get_settings().database_schema or None,
        )
        with context.begin_transaction():
            context.run_migrations()
