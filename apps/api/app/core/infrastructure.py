from dataclasses import dataclass
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from redis import Redis
from redis.backoff import NoBackoff
from redis.retry import Retry
from redis.exceptions import RedisError
from sqlalchemy import URL, make_url
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import API_DIR, Settings
from app.core.database import Database

LOCAL_INFRA_ENV = API_DIR.parent.parent / "infra" / ".env"


class LocalInfrastructureSettings(BaseSettings):
    """Read the Compose configuration only during local development."""

    model_config = SettingsConfigDict(extra="ignore")
    postgres_db: str = "understack"
    postgres_user: str = "understack"
    postgres_password: SecretStr | None = None
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    redis_port: int = Field(default=6379, ge=1, le=65535)


@dataclass(frozen=True)
class ConnectionURLs:
    database: URL | None
    redis: SecretStr | None


def resolve_connection_urls(settings: Settings) -> ConnectionURLs:
    database = None
    redis_url = settings.redis_url

    if settings.database_url is not None:
        try:
            database = make_url(settings.database_url.get_secret_value())
            if database.drivername != "postgresql+psycopg":
                raise ValueError("Unsupported database driver.")
        except (SQLAlchemyError, ValueError):
            raise ValueError(
                "UNDERSTACK_DATABASE_URL must be a valid postgresql+psycopg URL."
            ) from None

    if (
        settings.environment == "development"
        and (database is None or redis_url is None)
        and LOCAL_INFRA_ENV.is_file()
    ):
        local = LocalInfrastructureSettings(_env_file=LOCAL_INFRA_ENV)
        if database is None and local.postgres_password is not None:
            database = URL.create(
                "postgresql+psycopg",
                username=local.postgres_user,
                password=local.postgres_password.get_secret_value(),
                host="127.0.0.1",
                port=local.postgres_port,
                database=local.postgres_db,
            )
        if redis_url is None:
            redis_url = SecretStr(f"redis://127.0.0.1:{local.redis_port}/0")

    if redis_url is not None and not redis_url.get_secret_value().startswith(
        ("redis://", "rediss://")
    ):
        raise ValueError("UNDERSTACK_REDIS_URL must use redis:// or rediss://.")

    return ConnectionURLs(database=database, redis=redis_url)


def make_redis(url: SecretStr, *, worker: bool = False) -> Redis:
    try:
        return Redis.from_url(
            url.get_secret_value(),
            socket_connect_timeout=3,
            # RQ waits on blocking queue commands. Do not set its socket timeout
            # to the short timeout used by HTTP readiness probes.
            socket_timeout=None if worker else 3,
            decode_responses=False,
            **({} if worker else {"retry": Retry(NoBackoff(), 0)}),
        )
    except (ValueError, RedisError):
        raise ValueError("UNDERSTACK_REDIS_URL is invalid.") from None


CheckStatus = Literal["ok", "unavailable"]


class Infrastructure:
    def __init__(self, urls: ConnectionURLs) -> None:
        self.database = Database(urls.database) if urls.database is not None else None
        try:
            self.redis = make_redis(urls.redis) if urls.redis is not None else None
        except Exception:
            if self.database is not None:
                self.database.close()
            raise

    def check_database(self) -> CheckStatus:
        try:
            if self.database is not None and self.database.ping():
                return "ok"
        except (SQLAlchemyError, OSError):
            pass
        return "unavailable"

    def check_redis(self) -> CheckStatus:
        try:
            if self.redis is not None and self.redis.ping():
                return "ok"
        except (RedisError, OSError):
            pass
        return "unavailable"

    def close(self) -> None:
        try:
            if self.redis is not None:
                self.redis.close()
        finally:
            if self.database is not None:
                self.database.close()
