"""API contract and database tests without external services or credentials."""

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'test.db'}", api_key="unit-test-secret")
    with TestClient(app) as api:
        yield api


H = {"X-API-Key": "unit-test-secret"}


def test_health_no_auth(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_auth_is_required(client):
    assert client.get("/v1/products").status_code == 401
    assert client.get("/v1/products", headers={"X-API-Key": "bad"}).status_code == 401
    assert client.post("/v1/recommend", json={"activity": "hiking", "budget": 100}, headers={"X-API-Key": "bad"}).status_code == 401


def test_missing_server_key_is_not_public(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'unconfigured.db'}", api_key="")
    with TestClient(app) as api:
        assert api.get("/v1/products").status_code == 503


def test_database_seeding_and_listing(client):
    response = client.get("/v1/products", headers=H)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 18
    assert data["currency"] == "IDR"
    assert data["catalog_mode"] == "FICTIONAL_DEMO"
    assert all(p["stock_quantity"] == 10 for p in data["items"])


def test_product_detail(client):
    data = client.get("/v1/products/LGO-001", headers=H)
    assert data.status_code == 200
    assert data.json()["price"] == 420000
    assert client.get("/v1/products/MISSING", headers=H).status_code == 404


def test_search_filters_and_pagination(client):
    res = client.get("/v1/products", params={"search": "shoes", "limit": 1}, headers=H)
    assert res.status_code == 200
    assert len(res.json()["items"]) == 1
    assert res.json()["total"] >= 2
    res = client.get("/v1/products", params={"activity": "camping", "category": "tent"}, headers=H)
    assert res.status_code == 200
    assert all(p["category"] == "tent" and "camping" in p["activities"] for p in res.json()["items"])


@pytest.mark.parametrize("params", [{"limit": 101}, {"offset": -1}, {"category": "invalid"}, {"activity": "skiing"}])
def test_invalid_catalog_params(client, params):
    assert client.get("/v1/products", headers=H, params=params).status_code == 422


def test_recommend_budget_and_owned(client):
    request = {"activity": "hiking", "weather": "rain", "budget": 1_500_000, "owned": ["footwear"]}
    res = client.post("/v1/recommend", headers=H, json=request)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] <= request["budget"]
    assert not any(p["category"] == "footwear" for p in data["products"])
    assert data["remaining"] == request["budget"] - data["total"]
    assert all(p["stock_quantity"] > 0 for p in data["products"])


def test_outfit_endpoint(client):
    res = client.post("/v1/outfit", headers=H, json={"activity": "hiking", "weather": "cold", "budget": 2_000_000, "owned": [], "layered": True})
    assert res.status_code == 200
    assert res.json()["total"] <= 2_000_000
    assert res.json()["catalog_mode"] == "FICTIONAL_DEMO"


@pytest.mark.parametrize("payload", [
    {"activity": "skiing", "budget": 100},
    {"activity": "hiking", "budget": -5},
    {"activity": "hiking", "budget": 100, "owned": ["unknown"]},
    {"activity": "hiking", "budget": "oops"},
    {"activity": "hiking", "budget": 100, "extra_field": "ignored?"},
])
def test_bad_recommendation_request(client, payload):
    assert client.post("/v1/recommend", headers=H, json=payload).status_code == 422


def test_admin_stock_excludes_unavailable_product(client):
    request = {"activity": "hiking", "weather": "rain", "budget": 3_000_000, "owned": []}
    original = client.post("/v1/recommend", headers=H, json=request).json()
    sku = original["products"][0]["sku"]
    assert client.put(f"/v1/admin/products/{sku}/stock", headers=H, json={"stock_quantity": 0}).status_code == 200
    updated = client.post("/v1/recommend", headers=H, json=request).json()
    assert sku not in {p["sku"] for p in updated["products"]}
    assert client.get(f"/v1/products/{sku}", headers=H).json()["stock_quantity"] == 0


def test_admin_does_not_change_price(client):
    before = client.get("/v1/products/LGO-001", headers=H).json()["price"]
    result = client.put("/v1/admin/products/LGO-001/stock", headers=H, json={"stock_quantity": 2, "price": 1})
    assert result.status_code == 422
    assert client.get("/v1/products/LGO-001", headers=H).json()["price"] == before


def test_invalid_stock_change(client):
    assert client.put("/v1/admin/products/LGO-001/stock", headers=H, json={"stock_quantity": -1}).status_code == 422
    assert client.put("/v1/admin/products/MISSING/stock", headers=H, json={"stock_quantity": 3}).status_code == 404
    assert client.put("/v1/admin/products/LGO-001/stock", json={"stock_quantity": 3}).status_code == 401


def test_database_persists_stock_between_app_instances(tmp_path):
    path = f"sqlite:///{tmp_path / 'persist.db'}"
    with TestClient(create_app(database_url=path, api_key="unit-test-secret")) as api:
        assert api.put("/v1/admin/products/LGO-001/stock", headers=H, json={"stock_quantity": 7}).status_code == 200
    with TestClient(create_app(database_url=path, api_key="unit-test-secret")) as api:
        assert api.get("/v1/products/LGO-001", headers=H).json()["stock_quantity"] == 7
