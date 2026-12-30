from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.core.infrastructure import CheckStatus

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: Literal["understack-api"]


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    database: CheckStatus
    redis: CheckStatus


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Application liveness only; no dependency checks."""
    return HealthResponse(status="ok", service="understack-api")


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse, "description": "Dependency unavailable"}},
)
def readiness(request: Request, response: Response) -> ReadinessResponse:
    """Check database and Redis connectivity, not worker or migration readiness."""
    infrastructure = request.app.state.infrastructure
    database = infrastructure.check_database()
    redis = infrastructure.check_redis()
    ready = database == redis == "ok"
    if not ready:
        response.status_code = 503
    return ReadinessResponse(
        status="ready" if ready else "not_ready",
        database=database,
        redis=redis,
    )
