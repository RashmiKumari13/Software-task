import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
from app.services.cache import audit_cache


@pytest.fixture(autouse=True)
def reset_state():
    """Reset settings and clear cache before each test."""
    settings.ALLOW_PRIVATE_IPS = False
    TestClient(app).post("/api/v1/cache/clear")
    yield


@pytest.fixture
def client():
    """FastAPI TestClient fixture."""
    return TestClient(app)
