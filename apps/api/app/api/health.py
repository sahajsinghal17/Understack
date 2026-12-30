from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: Literal["understack-api"]


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Application liveness only; infrastructure readiness is added later."""
    return HealthResponse(status="ok", service="understack-api")
