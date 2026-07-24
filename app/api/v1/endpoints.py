import datetime
import time
from fastapi import APIRouter, Query, Request, Response, status
from fastapi.responses import JSONResponse

from app.core.security import validate_url_security
from app.models.schemas import (
    AuditRequest,
    AuditResponse,
    CacheStats,
    ErrorResponse,
    HealthResponse,
)
from app.services.audit_engine import perform_url_audit
from app.services.cache import audit_cache
from app.services.rate_limiter import rate_limiter

router = APIRouter()
START_TIME = time.time()


@router.post(
    "/audit",
    response_model=AuditResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid URL or SSRF protection triggered"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        504: {"model": ErrorResponse, "description": "Target server request timeout"},
    },
    summary="Perform deep URL audit",
    description="Validates target URL, checks cache window, fetches page metrics, computes security, SEO, latency, SSL scores and returns structured audit results."
)
async def create_audit(body: AuditRequest, request: Request, response: Response):
    req_id = getattr(request.state, "request_id", "system")
    target_url = validate_url_security(body.url)

    # Check cache if force_refresh is False
    if not body.force_refresh:
        cached_result = await audit_cache.get(target_url)
        if cached_result:
            # Clone response model with cached=True and current request_id
            result_dict = cached_result.model_dump()
            result_dict["cached"] = True
            result_dict["request_id"] = req_id
            response.headers["X-Cache"] = "HIT"
            return AuditResponse(**result_dict)

    response.headers["X-Cache"] = "MISS"
    audit_data = await perform_url_audit(target_url, request_id=req_id)
    
    # Store in cache
    await audit_cache.set(target_url, audit_data)
    return audit_data


@router.get(
    "/audit",
    response_model=AuditResponse,
    summary="Perform URL audit via GET request",
    description="Convenience GET endpoint for URL audits."
)
async def get_audit(
    request: Request,
    response: Response,
    url: str = Query(..., description="Target URL to audit", example="https://example.com"),
    force_refresh: bool = Query(False, description="Bypass cache")
):
    audit_req = AuditRequest(url=url, force_refresh=force_refresh)
    return await create_audit(audit_req, request, response)


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service Health Check",
    description="Returns service uptime, version, timestamp, and cache statistics."
)
async def health_check():
    uptime = round(time.time() - START_TIME, 2)
    c_stats = await audit_cache.get_stats()
    
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.datetime.utcnow().isoformat() + "Z",
        uptime_seconds=uptime,
        cache_stats=CacheStats(**c_stats)
    )


@router.get("/cache/stats", summary="Get cache metrics")
async def get_cache_stats():
    return await audit_cache.get_stats()


@router.post("/cache/clear", summary="Clear audit cache")
async def clear_cache():
    await audit_cache.clear()
    return {"message": "Audit cache cleared successfully."}
