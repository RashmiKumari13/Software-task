from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, HttpUrl


class AuditRequest(BaseModel):
    url: str = Field(
        ...,
        description="The URL to audit (must be a valid http or https web address)",
        example="https://example.com"
    )
    force_refresh: bool = Field(
        default=False,
        description="If True, bypasses cache and performs a fresh audit"
    )


class SecurityHeadersMetrics(BaseModel):
    score: int = Field(..., description="Security headers score (0-100)")
    strict_transport_security: bool = False
    content_security_policy: bool = False
    x_frame_options: bool = False
    x_content_type_options: bool = False
    referrer_policy: bool = False
    permissions_policy: bool = False
    missing_headers: List[str] = Field(default_factory=list)


class SEOMetrics(BaseModel):
    score: int = Field(..., description="SEO score (0-100)")
    title: Optional[str] = None
    meta_description: Optional[str] = None
    h1_count: int = 0
    has_open_graph: bool = False
    has_canonical: bool = False
    canonical_url: Optional[str] = None


class SSLMetrics(BaseModel):
    is_secure: bool = False
    valid: bool = False
    issuer: Optional[str] = None
    days_until_expiration: Optional[int] = None
    error: Optional[str] = None


class PerformanceMetrics(BaseModel):
    response_time_ms: float = Field(..., description="HTTP latency in milliseconds")
    content_length_bytes: int = 0
    content_type: Optional[str] = None
    redirect_count: int = 0
    final_url: str
    is_compressed: bool = False


class AuditResponse(BaseModel):
    id: str = Field(..., description="Unique audit result ID")
    url: str = Field(..., description="Target audited URL")
    status_code: int = Field(..., description="HTTP status code of audited site")
    status_text: str = Field(..., description="HTTP status text")
    pulse_score: int = Field(..., description="Overall Page Pulse Score (0-100)")
    grade: str = Field(..., description="Letter grade (A+, A, B, C, D, F)")
    security: SecurityHeadersMetrics
    seo: SEOMetrics
    ssl: SSLMetrics
    performance: PerformanceMetrics
    cached: bool = Field(default=False, description="True if response was served from cache")
    audited_at: str = Field(..., description="ISO 8601 UTC timestamp of audit execution")
    request_id: str = Field(..., description="Correlation request ID")


class ErrorDetail(BaseModel):
    code: str = Field(..., description="Machine readable error code")
    message: str = Field(..., description="Human readable error description")
    details: Optional[Any] = None
    request_id: str
    timestamp: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class CacheStats(BaseModel):
    hits: int
    misses: int
    hit_ratio: float
    total_items: int
    max_items: int
    ttl_seconds: int


class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str = "1.0.0"
    timestamp: str
    uptime_seconds: float
    cache_stats: CacheStats
