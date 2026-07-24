from fastapi.testclient import TestClient


def test_health_check_endpoint(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "uptime_seconds" in data
    assert "cache_stats" in data


def test_cache_stats_and_clear_endpoints(client: TestClient):
    res_stats = client.get("/api/v1/cache/stats")
    assert res_stats.status_code == 200
    assert "hits" in res_stats.json()

    res_clear = client.post("/api/v1/cache/clear")
    assert res_clear.status_code == 200
    assert res_clear.json()["message"] == "Audit cache cleared successfully."
