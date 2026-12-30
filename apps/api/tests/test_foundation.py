import logging
from collections.abc import Iterator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import AppError
from app.main import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app(
        Settings(
            environment="test",
            cors_origins=["http://localhost:3000"],
            _env_file=None,
        )
    )

    @app.get("/test/items/{item_id}")
    async def item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    @app.get("/test/failure")
    async def failure() -> None:
        raise RuntimeError("private internal detail")

    @app.get("/test/conflict")
    async def conflict() -> None:
        raise AppError(409, "stale_generation", "Refresh the repository and try again.")

    with TestClient(app) as test_client:
        yield test_client


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "understack-api"}
    UUID(response.headers["X-Request-ID"])
    next_response = client.get(
        "/api/health", headers={"X-Request-ID": "untrusted-id"}
    )
    assert next_response.headers["X-Request-ID"] not in {
        "untrusted-id",
        response.headers["X-Request-ID"],
    }


@pytest.mark.parametrize(
    ("method", "path", "status", "code"),
    [
        ("GET", "/api/unknown", 404, "not_found"),
        ("POST", "/api/health", 405, "method_not_allowed"),
        ("GET", "/test/items/not-an-integer", 422, "validation_error"),
        ("GET", "/test/conflict", 409, "stale_generation"),
        ("GET", "/test/failure", 500, "internal_error"),
    ],
)
def test_errors(client: TestClient, method: str, path: str, status: int, code: str) -> None:
    response = client.request(method, path, headers={"Origin": "http://localhost:3000"})
    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert error["message"]
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
    assert "private internal detail" not in response.text
    assert "not-an-integer" not in response.text


def test_method_not_allowed_preserves_allow_header(client: TestClient) -> None:
    assert "GET" in client.post("/api/health").headers["Allow"]


def test_allowed_cors_preflight(client: TestClient) -> None:
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization",
        },
    )
    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"


def test_disallowed_cors_preflight(client: TestClient) -> None:
    response = client.options(
        "/api/health",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 400
    assert "Access-Control-Allow-Origin" not in response.headers


def test_production_defaults() -> None:
    settings = Settings(environment="production", cors_origins=None, _env_file=None)
    assert settings.allowed_origins == []
    with TestClient(create_app(settings)) as client:
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404


def test_development_openapi(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/health" in response.json()["paths"]


@pytest.mark.parametrize("origin", ["*", "https://example.com/path", "https://user@example.com"])
def test_invalid_cors_origin(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(cors_origins=[origin], _env_file=None)


def test_environment_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("UNDERSTACK_ENVIRONMENT", "production")
    monkeypatch.setenv("UNDERSTACK_CORS_ORIGINS", '["https://understack.example"]')
    settings = Settings(_env_file=None)
    assert settings.environment == "production"
    assert settings.allowed_origins == ["https://understack.example"]

def test_request_logs_do_not_include_raw_path_or_query(client: TestClient) -> None:
    records: list[logging.LogRecord] = []

    class CaptureHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(record)

    logger = logging.getLogger("understack")
    capture = CaptureHandler()
    logger.addHandler(capture)
    try:
        response = client.get("/test/items/12345?secret=private-value")
        assert response.status_code == 200
    finally:
        logger.removeHandler(capture)

    completed = [record for record in records if record.getMessage() == "request_completed"]
    assert len(completed) == 1
    record = completed[0]
    assert record.route == "/test/items/{item_id}"
    assert record.request_id == response.headers["X-Request-ID"]
    assert record.status_code == 200
    assert "private-value" not in str(record.__dict__)
    assert "12345" not in record.route
