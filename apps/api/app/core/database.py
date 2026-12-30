from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import URL, Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.errors import AppError


class Base(DeclarativeBase):
    """Shared metadata for domain models introduced in later milestones."""


def make_engine(url: URL) -> Engine:
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_timeout=3,
        connect_args={"connect_timeout": 3},
        hide_parameters=True,
    )


class Database:
    def __init__(self, url: URL) -> None:
        self.engine = make_engine(url)
        self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)

    def ping(self) -> bool:
        with self.engine.connect() as connection:
            return connection.execute(text("SELECT 1")).scalar_one() == 1

    def close(self) -> None:
        self.engine.dispose()


def get_db_session(request: Request) -> Iterator[Session]:
    """One session per request; services explicitly commit successful writes."""
    database = request.app.state.infrastructure.database
    if database is None:
        raise AppError(503, "database_unavailable", "Database access is unavailable.")
    with database.sessions() as session:
        # Closing rolls back an uncommitted transaction and returns the connection.
        yield session
