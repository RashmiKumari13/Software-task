import asyncio
import datetime
import socket
import ssl
import time
import uuid
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.core.logger import logger
from app.models.schemas import (
    AuditResponse,
    PerformanceMetrics,
    SEOMetrics,
    SecurityHeadersMetrics,
    SSLMetrics,
)

# Concurrency limiting semaphore
audit_semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_AUDITS)


def compute_grade(score: int) -> str:
    if score >= 95:
        return "A+"
    elif score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"


def check_ssl_cert(hostname: str, port: int = 443) -> SSLMetrics:
    """Inspect SSL/TLS certificate for an HTTPS host."""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((hostname, port), timeout=4.0) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssLSock:
                cert = ssLSock.getpeercert()
                if not cert:
                    return SSLMetrics(is_secure=True, valid=False, error="No certificate presented")

                # Expiration parsing
                not_after_str = cert.get("notAfter")
                days_left = None
                if not_after_str:
                    # Format: 'May 24 12:00:00 2026 GMT'
                    not_after = datetime.datetime.strptime(not_after_str, "%b %d %H:%M:%S %Y %Z")
                    now = datetime.datetime.utcnow()
                    days_left = (not_after - now).days

                # Issuer parsing
                issuer_dict = dict(x[0] for x in cert.get("issuer", ()))
                issuer_name = issuer_dict.get("organizationName") or issuer_dict.get("commonName") or "Unknown Issuer"

                return SSLMetrics(
                    is_secure=True,
                    valid=(days_left is None or days_left > 0),
                    issuer=issuer_name,
                    days_until_expiration=days_left
                )
    except Exception as e:
        logger.warning(f"SSL check failed for {hostname}: {str(e)}")
        return SSLMetrics(is_secure=True, valid=False, error=str(e))


def analyze_security_headers(headers: httpx.Headers) -> SecurityHeadersMetrics:
    h_lower = {k.lower(): v for k, v in headers.items()}
    
    hsts = "strict-transport-security" in h_lower
    csp = "content-security-policy" in h_lower
    x_frame = "x-frame-options" in h_lower
    x_content_type = "x-content-type-options" in h_lower
    referrer = "referrer-policy" in h_lower
    permissions = "permissions-policy" in h_lower

    missing = []
    if not hsts:
        missing.append("Strict-Transport-Security")
    if not csp:
        missing.append("Content-Security-Policy")
    if not x_frame:
        missing.append("X-Frame-Options")
    if not x_content_type:
        missing.append("X-Content-Type-Options")
    if not referrer:
        missing.append("Referrer-Policy")
    if not permissions:
        missing.append("Permissions-Policy")

    total_checks = 6
    passed_checks = total_checks - len(missing)
    score = int((passed_checks / total_checks) * 100)

    return SecurityHeadersMetrics(
        score=score,
        strict_transport_security=hsts,
        content_security_policy=csp,
        x_frame_options=x_frame,
        x_content_type_options=x_content_type,
        referrer_policy=referrer,
        permissions_policy=permissions,
        missing_headers=missing,
    )


def analyze_seo(html_content: str) -> SEOMetrics:
    if not html_content:
        return SEOMetrics(score=0)

    try:
        soup = BeautifulSoup(html_content, "html.parser")
        
        # Title check
        title_tag = soup.find("title")
        title = title_tag.string.strip() if title_tag and title_tag.string else None
        
        # Meta description check
        meta_desc_tag = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "description"})
        meta_desc = meta_desc_tag.get("content", "").strip() if meta_desc_tag else None

        # H1 check
        h1_tags = soup.find_all("h1")
        h1_count = len(h1_tags)

        # OpenGraph check
        og_tag = soup.find("meta", attrs={"property": lambda x: x and x.lower().startswith("og:")})
        has_og = og_tag is not None

        # Canonical check
        canonical_tag = soup.find("link", attrs={"rel": lambda x: x and "canonical" in x.lower()})
        has_canonical = canonical_tag is not None
        canonical_url = canonical_tag.get("href") if canonical_tag else None

        # Score calculation
        score_points = 0
        if title:
            score_points += 30
        if meta_desc:
            score_points += 25
        if h1_count == 1:
            score_points += 20
        elif h1_count > 1:
            score_points += 10
        if has_og:
            score_points += 15
        if has_canonical:
            score_points += 10

        return SEOMetrics(
            score=min(100, score_points),
            title=title,
            meta_description=meta_desc,
            h1_count=h1_count,
            has_open_graph=has_og,
            has_canonical=has_canonical,
            canonical_url=canonical_url,
        )
    except Exception as e:
        logger.warning(f"SEO parsing error: {str(e)}")
        return SEOMetrics(score=0)


def calculate_latency_score(response_time_ms: float) -> int:
    if response_time_ms <= 200:
        return 100
    elif response_time_ms <= 500:
        return 90
    elif response_time_ms <= 1000:
        return 75
    elif response_time_ms <= 2000:
        return 50
    else:
        return 25


async def perform_url_audit(target_url: str, request_id: str) -> AuditResponse:
    """
    Core function to audit an external URL with concurrency limits, timeouts, and metric computation.
    """
    parsed = urlparse(target_url)
    is_https = parsed.scheme.lower() == "https"
    hostname = parsed.hostname or ""

    async with audit_semaphore:
        logger.info(f"Starting URL audit for: {target_url}", extra={"request_id": request_id})
        start_time = time.perf_counter()

        headers = {
            "User-Agent": "PagePulse-Auditor/1.0 (+https://github.com/pagepulse)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
        }

        transport = httpx.AsyncHTTPTransport(retries=1)
        async with httpx.AsyncClient(transport=transport, timeout=settings.REQUEST_TIMEOUT_SECONDS, follow_redirects=True) as client:
            try:
                response = await client.get(target_url, headers=headers)
                elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
                
                status_code = response.status_code
                status_text = response.reason_phrase or "OK"
                content_type = response.headers.get("content-type", "")
                content_length = len(response.content)
                is_compressed = "gzip" in response.headers.get("content-encoding", "") or "br" in response.headers.get("content-encoding", "")
                redirect_count = len(response.history)
                final_url = str(response.url)

                # HTML Content parsing
                html_text = ""
                if "text/html" in content_type.lower() or "application/xhtml+xml" in content_type.lower() or not content_type:
                    html_text = response.text[:settings.MAX_RESPONSE_BODY_BYTES]

            except httpx.TimeoutException:
                elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
                raise TimeoutError(f"Request to '{target_url}' timed out after {settings.REQUEST_TIMEOUT_SECONDS}s.")
            except httpx.RequestError as exc:
                raise RuntimeError(f"Failed to connect to '{target_url}': {str(exc)}")

        # Perform sub-audits
        security_metrics = analyze_security_headers(response.headers)
        seo_metrics = analyze_seo(html_text)

        # SSL Check
        if is_https:
            ssl_metrics = await asyncio.to_thread(check_ssl_cert, hostname)
        else:
            ssl_metrics = SSLMetrics(is_secure=False, valid=False, error="HTTP protocol (Not secure)")

        # Latency score
        latency_score = calculate_latency_score(elapsed_ms)
        ssl_score = 100 if (ssl_metrics.is_secure and ssl_metrics.valid) else (50 if ssl_metrics.is_secure else 0)

        # Overall Pulse Score Calculation
        # Weights: Security (35%), SEO (25%), Latency (25%), SSL (15%)
        weighted_score = (
            (security_metrics.score * 0.35) +
            (seo_metrics.score * 0.25) +
            (latency_score * 0.25) +
            (ssl_score * 0.15)
        )
        pulse_score = max(0, min(100, int(round(weighted_score))))
        grade = compute_grade(pulse_score)

        performance_metrics = PerformanceMetrics(
            response_time_ms=elapsed_ms,
            content_length_bytes=content_length,
            content_type=content_type,
            redirect_count=redirect_count,
            final_url=final_url,
            is_compressed=is_compressed,
        )

        audit_id = f"audit_{uuid.uuid4().hex[:12]}"
        audited_at = datetime.datetime.utcnow().isoformat() + "Z"

        return AuditResponse(
            id=audit_id,
            url=target_url,
            status_code=status_code,
            status_text=status_text,
            pulse_score=pulse_score,
            grade=grade,
            security=security_metrics,
            seo=seo_metrics,
            ssl=ssl_metrics,
            performance=performance_metrics,
            cached=False,
            audited_at=audited_at,
            request_id=request_id,
        )
