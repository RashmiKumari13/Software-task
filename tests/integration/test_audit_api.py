from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from app.models.schemas import AuditResponse, SecurityHeadersMetrics, SEOMetrics, SSLMetrics, PerformanceMetrics


def mock_audit_response(url: str, request_id: str):
    return AuditResponse(
        id="audit_mock123",
        url=url,
        status_code=200,
        status_text="OK",
        pulse_score=95,
        grade="A+",
        security=SecurityHeadersMetrics(score=100, strict_transport_security=True),
        seo=SEOMetrics(score=90, title="Mock Page"),
        ssl=SSLMetrics(is_secure=True, valid=True, issuer="Mock Issuer"),
        performance=PerformanceMetrics(response_time_ms=120.0, content_length_bytes=1024, final_url=url),
        cached=False,
        audited_at="2026-07-24T20:40:00Z",
        request_id=request_id
    )


@patch("app.api.v1.endpoints.perform_url_audit")
def test_post_audit_success_and_caching(mock_perform, client: TestClient):
    mock_perform.side_effect = lambda url, request_id: mock_audit_response(url, request_id)

    # 1. First Audit Request (Cache MISS)
    res1 = client.post("/api/v1/audit", json={"url": "https://example.com"})
    assert res1.status_code == 200
    assert res1.headers["X-Cache"] == "MISS"
    data1 = res1.json()
    assert data1["pulse_score"] == 95
    assert data1["cached"] is False
    assert "X-Request-ID" in res1.headers

    # 2. Second Audit Request for same URL (Cache HIT)
    res2 = client.post("/api/v1/audit", json={"url": "https://example.com"})
    assert res2.status_code == 200
    assert res2.headers["X-Cache"] == "HIT"
    data2 = res2.json()
    assert data2["cached"] is True
    # perform_url_audit should only be called once because second request hit cache
    assert mock_perform.call_count == 1

    # 3. Third Audit Request with force_refresh=True (Bypasses Cache)
    res3 = client.post("/api/v1/audit", json={"url": "https://example.com", "force_refresh": True})
    assert res3.status_code == 200
    assert res3.headers["X-Cache"] == "MISS"
    assert mock_perform.call_count == 2


def test_ssrf_blocked_request(client: TestClient):
    res = client.post("/api/v1/audit", json={"url": "http://127.0.0.1"})
    assert res.status_code == 400
    data = res.json()
    assert data["error"]["code"] == "SSRF_PROTECTION_ERROR"
    assert "forbidden" in data["error"]["message"].lower()


def test_get_audit_endpoint(client: TestClient):
    with patch("app.api.v1.endpoints.perform_url_audit") as mock_perform:
        mock_perform.side_effect = lambda url, request_id: mock_audit_response(url, request_id)
        res = client.get("/api/v1/audit?url=https://github.com")
        assert res.status_code == 200
        assert res.json()["url"] == "https://github.com"
