from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import Settings
from app.core.database import Base
from app.core.infrastructure import resolve_connection_urls

target_metadata = Base.metadata


def database_url():
    url = resolve_connection_urls(Settings()).database
    if url is None:
        raise RuntimeError("Database configuration is missing.")
    return url


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(
        database_url(),
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": 3},
        hide_parameters=True,
    )
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
