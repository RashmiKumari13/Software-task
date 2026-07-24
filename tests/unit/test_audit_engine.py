import httpx
from app.services.audit_engine import (
    analyze_security_headers,
    analyze_seo,
    calculate_latency_score,
    compute_grade,
)


def test_grade_calculation():
    assert compute_grade(98) == "A+"
    assert compute_grade(91) == "A"
    assert compute_grade(84) == "B"
    assert compute_grade(72) == "C"
    assert compute_grade(65) == "D"
    assert compute_grade(45) == "F"


def test_latency_score():
    assert calculate_latency_score(150) == 100
    assert calculate_latency_score(400) == 90
    assert calculate_latency_score(800) == 75
    assert calculate_latency_score(1500) == 50
    assert calculate_latency_score(2500) == 25


def test_security_headers_analysis():
    headers = httpx.Headers({
        "Strict-Transport-Security": "max-age=31536000",
        "Content-Security-Policy": "default-src 'self'",
        "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Permissions-Policy": "geolocation=()",
    })
    sec = analyze_security_headers(headers)
    assert sec.score == 100
    assert len(sec.missing_headers) == 0


def test_seo_analysis():
    html = """
    <html>
      <head>
        <title>Test Page Title</title>
        <meta name="description" content="This is a test description for SEO audit.">
        <meta property="og:image" content="https://test.com/og.png">
        <link rel="canonical" href="https://test.com">
      </head>
      <body>
        <h1>Main Heading</h1>
      </body>
    </html>
    """
    seo = analyze_seo(html)
    assert seo.title == "Test Page Title"
    assert seo.meta_description == "This is a test description for SEO audit."
    assert seo.h1_count == 1
    assert seo.has_open_graph is True
    assert seo.has_canonical is True
    assert seo.score == 100
