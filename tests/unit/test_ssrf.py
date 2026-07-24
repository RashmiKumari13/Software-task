import pytest
from app.core.security import validate_url_security, SSRFValidationError
from app.config import settings


def test_valid_urls():
    assert validate_url_security("https://example.com") == "https://example.com"
    assert validate_url_security("http://github.com/foo") == "http://github.com/foo"
    assert validate_url_security("example.com") == "https://example.com"


def test_ssrf_blocked_loopback():
    with pytest.raises(SSRFValidationError, match="forbidden for security"):
        validate_url_security("http://127.0.0.1")

    with pytest.raises(SSRFValidationError, match="forbidden for security"):
        validate_url_security("http://localhost:8000")

    with pytest.raises(SSRFValidationError, match="forbidden for security"):
        validate_url_security("http://0.0.0.0")


def test_ssrf_blocked_cloud_metadata():
    with pytest.raises(SSRFValidationError, match="SSRF Protection"):
        validate_url_security("http://169.254.169.254/latest/meta-data/")

    with pytest.raises(SSRFValidationError, match="SSRF Protection"):
        validate_url_security("http://metadata.google.internal")


def test_invalid_protocol():
    with pytest.raises(SSRFValidationError, match="Unsupported protocol scheme"):
        validate_url_security("ftp://example.com")

    with pytest.raises(SSRFValidationError, match="Unsupported protocol scheme"):
        validate_url_security("file:///etc/passwd")


def test_allow_private_ips_toggle():
    settings.ALLOW_PRIVATE_IPS = True
    # Should not raise when explicitly allowed for mock testing
    url = validate_url_security("http://127.0.0.1:8000")
    assert url == "http://127.0.0.1:8000"
