import logging
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.core.errors import HTTP_ERRORS, error_response


def register_request_middleware(app: FastAPI, logger: logging.Logger) -> None:
    @app.middleware("http")
    async def track_request(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Generate internally so untrusted request headers cannot forge log identifiers.
        request_id = str(uuid4())
        request.state.request_id = request_id
        started = perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            logger.error(
                "request_failed",
                extra={
                    "request_id": request_id,
                    "exception_type": type(exc).__name__,
                },
            )
            code, message = HTTP_ERRORS[500]
            response = error_response(request, 500, code, message)

        response.headers["X-Request-ID"] = request_id
        # The installed FastAPI exposes the original, router-relative template.
        # Built-in routes may not expose a template; never substitute a raw URL.
        route = getattr(request.scope.get("route"), "path", "<unresolved>")
        logger.info(
            "request_completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "route": route,
                "status_code": response.status_code,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
            },
        )
        return response
