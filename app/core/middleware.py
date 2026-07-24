import datetime
import uuid
from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.logger import logger, request_id_ctx
from app.core.security import SSRFValidationError
from app.models.schemas import ErrorDetail, ErrorResponse
from app.services.rate_limiter import rate_limiter


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware to ensure every request has an X-Request-ID header
    and propagates it into contextvars for log correlation.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        req_id = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4().hex[:12]}"
        request_id_ctx.set(req_id)
        request.state.request_id = req_id

        logger.info(f"Incoming {request.method} {request.url.path}", extra={"client_ip": request.client.host if request.client else "unknown"})

        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """
    Middleware for IP-based rate limiting on API endpoints.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Only rate limit API routes
        if request.url.path.startswith("/api/"):
            client_ip = request.client.host if request.client else "127.0.0.1"
            # Support X-Forwarded-For if behind reverse proxy
            forwarded_for = request.headers.get("X-Forwarded-For")
            if forwarded_for:
                client_ip = forwarded_for.split(",")[0].strip()

            is_limited, remaining, reset_after = await rate_limiter.is_rate_limited(client_ip)

            if is_limited:
                req_id = getattr(request.state, "request_id", "system")
                logger.warning(f"Rate limit exceeded for IP: {client_ip}", extra={"request_id": req_id})
                
                err_payload = ErrorResponse(
                    error=ErrorDetail(
                        code="RATE_LIMIT_EXCEEDED",
                        message=f"Rate limit exceeded. Maximum {rate_limiter.max_requests} requests per {rate_limiter.window_seconds}s.",
                        details={"retry_after_seconds": reset_after},
                        request_id=req_id,
                        timestamp=datetime.datetime.utcnow().isoformat() + "Z"
                    )
                )
                res = JSONResponse(status_code=status.HTTP_429_TOO_MANY_REQUESTS, content=err_payload.model_dump())
                res.headers["X-RateLimit-Limit"] = str(rate_limiter.max_requests)
                res.headers["X-RateLimit-Remaining"] = "0"
                res.headers["X-RateLimit-Reset"] = str(reset_after)
                res.headers["Retry-After"] = str(reset_after)
                return res

            response = await call_next(request)
            response.headers["X-RateLimit-Limit"] = str(rate_limiter.max_requests)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            return response

        return await call_next(request)


def setup_exception_handlers(app):
    """
    Global custom exception handlers returning structured JSON error responses.
    """

    @app.exception_handler(SSRFValidationError)
    async def ssrf_exception_handler(request: Request, exc: SSRFValidationError):
        req_id = getattr(request.state, "request_id", "system")
        err_payload = ErrorResponse(
            error=ErrorDetail(
                code="SSRF_PROTECTION_ERROR",
                message=str(exc),
                request_id=req_id,
                timestamp=datetime.datetime.utcnow().isoformat() + "Z"
            )
        )
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=err_payload.model_dump())

    @app.exception_handler(TimeoutError)
    async def timeout_exception_handler(request: Request, exc: TimeoutError):
        req_id = getattr(request.state, "request_id", "system")
        err_payload = ErrorResponse(
            error=ErrorDetail(
                code="REQUEST_TIMEOUT",
                message=str(exc),
                request_id=req_id,
                timestamp=datetime.datetime.utcnow().isoformat() + "Z"
            )
        )
        return JSONResponse(status_code=status.HTTP_504_GATEWAY_TIMEOUT, content=err_payload.model_dump())

    @app.exception_handler(RuntimeError)
    async def runtime_exception_handler(request: Request, exc: RuntimeError):
        req_id = getattr(request.state, "request_id", "system")
        err_payload = ErrorResponse(
            error=ErrorDetail(
                code="AUDIT_FETCH_FAILED",
                message=str(exc),
                request_id=req_id,
                timestamp=datetime.datetime.utcnow().isoformat() + "Z"
            )
        )
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content=err_payload.model_dump())

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        req_id = getattr(request.state, "request_id", "system")
        logger.error(f"Unhandled exception: {str(exc)}", exc_info=True, extra={"request_id": req_id})
        err_payload = ErrorResponse(
            error=ErrorDetail(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected server error occurred.",
                details=str(exc) if app.debug else None,
                request_id=req_id,
                timestamp=datetime.datetime.utcnow().isoformat() + "Z"
            )
        )
        return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=err_payload.model_dump())
