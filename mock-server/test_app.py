from app import app


def test_health():
    client = app.test_client()

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy", "service": "mock-server"}


def test_health_stays_public_when_api_key_configured(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("API_KEY", "secret")

    response = client.get("/api/health")

    assert response.status_code == 200


def test_list_customers_returns_paginated_response(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("API_KEY", "secret")

    response = client.get("/api/customers?page=1&limit=5", headers={"X-API-Key": "secret"})
    body = response.get_json()

    assert response.status_code == 200
    assert len(body["data"]) == 5
    assert body["total"] >= 20
    assert body["page"] == 1
    assert body["limit"] == 5


def test_list_customers_rejects_invalid_pagination(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("API_KEY", "secret")

    response = client.get("/api/customers?page=0&limit=5", headers={"X-API-Key": "secret"})

    assert response.status_code == 400
    assert response.get_json() == {"error": "page and limit must be positive"}


def test_list_customers_rejects_large_limit(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("API_KEY", "secret")

    response = client.get("/api/customers?page=1&limit=101", headers={"X-API-Key": "secret"})

    assert response.status_code == 400
    assert response.get_json() == {"error": "limit must be less than or equal to 100"}


def test_customers_requires_configured_api_key(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("API_KEY", "secret")

    response = client.get("/api/customers?page=1&limit=5")

    assert response.status_code == 401
    assert response.get_json() == {"error": "Unauthorized"}


def test_customers_rejects_when_api_key_is_not_configured(monkeypatch):
    client = app.test_client()
    monkeypatch.delenv("API_KEY", raising=False)

    response = client.get("/api/customers?page=1&limit=5")

    assert response.status_code == 401
    assert response.get_json() == {"error": "Unauthorized"}


def test_customers_accepts_api_key_when_configured(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("API_KEY", "secret")

    response = client.get("/api/customers?page=1&limit=5", headers={"X-API-Key": "secret"})

    assert response.status_code == 200


def test_get_customer_by_id(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("API_KEY", "secret")

    response = client.get("/api/customers/CUST001", headers={"X-API-Key": "secret"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["customer_id"] == "CUST001"


def test_get_customer_by_id_returns_404(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("API_KEY", "secret")

    response = client.get("/api/customers/UNKNOWN", headers={"X-API-Key": "secret"})

    assert response.status_code == 404
    assert response.get_json() == {"error": "Customer UNKNOWN not found"}
