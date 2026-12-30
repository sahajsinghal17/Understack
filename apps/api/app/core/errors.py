from typing import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class AppError(Exception):
    """A deliberate domain error with a stable code and safe public message."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


HTTP_ERRORS = {
    400: ("bad_request", "Check the request and try again."),
    401: ("unauthenticated", "Sign in to continue."),
    403: ("forbidden", "You do not have permission to perform this action."),
    404: ("not_found", "The requested resource was not found."),
    405: ("method_not_allowed", "This HTTP method is not supported for this resource."),
    409: ("conflict", "The resource is in a conflicting state. Refresh and try again."),
    413: ("payload_too_large", "The request exceeds the permitted size."),
    422: ("validation_error", "Check the supplied request fields and try again."),
    429: ("rate_limited", "Too many requests. Wait and try again."),
    500: ("internal_error", "An unexpected error occurred. Try again later."),
    503: ("service_unavailable", "The service is temporarily unavailable."),
}


def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            request_id=request.state.request_id,
        )
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(),
        headers=headers,
    )


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(request, exc.status_code, exc.code, exc.message)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code, message = HTTP_ERRORS.get(
            exc.status_code, ("http_error", "The request could not be completed.")
        )
        # Preserve protocol headers such as Allow and WWW-Authenticate, not raw detail.
        return error_response(request, exc.status_code, code, message, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        code, message = HTTP_ERRORS[422]
        # Never reflect raw input, which may contain private code or credentials.
        return error_response(request, 422, code, message)
