from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.core.infrastructure import (
    ConnectionURLs,
    Infrastructure,
    resolve_connection_urls,
)
from app.main import create_app


@pytest.fixture
def local_env(tmp_path, monkeypatch):
    local = tmp_path / ".env"
    local.write_text(
        "POSTGRES_DB=local_db\n"
        "POSTGRES_USER=local_user\n"
        "POSTGRES_PASSWORD=local-password@special\n"
        "POSTGRES_PORT=5433\n"
        "REDIS_PORT=6380\n"
    )
    for key in (
        "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD",
        "POSTGRES_PORT", "REDIS_PORT", "UNDERSTACK_DATABASE_URL",
        "UNDERSTACK_REDIS_URL",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr("app.core.infrastructure.LOCAL_INFRA_ENV", local)
    return local


def test_development_reuses_local_port_and_credentials(local_env) -> None:
    urls = resolve_connection_urls(Settings(environment="development", _env_file=None))
    assert urls.database is not None
    assert urls.database.drivername == "postgresql+psycopg"
    assert urls.database.host == "127.0.0.1"
    assert urls.database.port == 5433
    assert urls.database.database == "local_db"
    assert urls.database.password == "local-password@special"
    assert "local-password@special" not in repr(urls.database)
    assert urls.redis is not None
    assert urls.redis.get_secret_value() == "redis://127.0.0.1:6380/0"


@pytest.mark.parametrize("environment", ["production", "test"])
def test_non_development_does_not_use_local_credentials(local_env, environment) -> None:
    urls = resolve_connection_urls(Settings(environment=environment, _env_file=None))
    assert urls.database is None
    assert urls.redis is None


def test_explicit_connection_overrides(local_env) -> None:
    settings = Settings(
        environment="development",
        database_url="postgresql+psycopg://user:password@db.example:5440/db",
        redis_url="rediss://redis.example:6381/0",
        _env_file=None,
    )
    urls = resolve_connection_urls(settings)
    assert urls.database is not None and urls.database.host == "db.example"
    assert urls.redis is not None
    assert urls.redis.get_secret_value() == "rediss://redis.example:6381/0"


def test_missing_configuration_keeps_liveness_but_not_readiness(local_env) -> None:
    app = create_app(Settings(environment="test", _env_file=None))
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        response = client.get("/api/ready")
        assert response.status_code == 503
        assert response.json() == {
            "status": "not_ready",
            "database": "unavailable",
            "redis": "unavailable",
        }
        assert response.headers["X-Request-ID"]


@pytest.mark.parametrize(
    ("database", "redis", "status_code", "status"),
    [
        ("ok", "ok", 200, "ready"),
        ("unavailable", "ok", 503, "not_ready"),
        ("ok", "unavailable", 503, "not_ready"),
    ],
)
def test_readiness_statuses(local_env, monkeypatch, database, redis, status_code, status):
    app = create_app(Settings(environment="test", _env_file=None))
    with TestClient(app) as client:
        infrastructure = app.state.infrastructure
        monkeypatch.setattr(infrastructure, "check_database", lambda: database)
        monkeypatch.setattr(infrastructure, "check_redis", lambda: redis)
        response = client.get("/api/ready")
        assert response.status_code == status_code
        assert response.json() == {
            "status": status,
            "database": database,
            "redis": redis,
        }


def test_dependency_errors_are_safe() -> None:
    infrastructure = Infrastructure(ConnectionURLs(database=None, redis=None))
    infrastructure.database = Mock()
    infrastructure.database.ping.side_effect = OperationalError(
        "secret query", {"secret": "private"}, Exception("password")
    )
    infrastructure.redis = Mock()
    infrastructure.redis.ping.side_effect = RedisConnectionError("private endpoint")
    assert infrastructure.check_database() == "unavailable"
    assert infrastructure.check_redis() == "unavailable"
    infrastructure.close()
    infrastructure.database.close.assert_called_once()
    infrastructure.redis.close.assert_called_once()


def test_invalid_db_driver_rejected() -> None:
    settings = Settings(
        environment="test", database_url="sqlite:///private.db", _env_file=None
    )
    with pytest.raises(ValueError, match="postgresql\\+psycopg"):
        resolve_connection_urls(settings)
