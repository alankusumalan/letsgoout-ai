"""LetsGoOut AI v0.5 API contracts and fictional stock audit tests."""
import pytest
from fastapi.testclient import TestClient

from backend.app import create_app

CUSTOMER = {"X-API-Key": "unit-customer-key"}
ADMIN = {"X-API-Key": "unit-admin-key"}


@pytest.fixture
def client(tmp_path):
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'demo.db'}",
        api_key="unit-customer-key",
        admin_api_key="unit-admin-key",
    )
    with TestClient(app) as api:
        yield api


def stock_payload(version=1, amount=0, reason="Demo stock check"):
    return {"stock_quantity": amount, "expected_version": version, "reason": reason}


def test_health_no_auth(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["version"] == "1.0.0"


def test_auth_is_required(client):
    assert client.get("/v1/products").status_code == 401
    assert client.get("/v1/products", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.post("/v1/recommend", json={"activity": "hiking", "budget": 100}).status_code == 401


def test_missing_auth_config_fails_closed(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'noauth.db'}", api_key="", admin_api_key="")
    with TestClient(app) as api:
        assert api.get("/v1/products").status_code == 503


def test_equal_auth_keys_fail_closed(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'badkeys.db'}", api_key="same", admin_api_key="same")
    with TestClient(app) as api:
        assert api.get("/v1/products", headers={"X-API-Key": "same"}).status_code == 503
        assert api.put("/v1/admin/products/LGO-001/stock", headers={"X-API-Key": "same"}, json=stock_payload()).status_code == 503


def test_customer_cannot_mutate_or_read_audit(client):
    assert client.put("/v1/admin/products/LGO-001/stock", headers=CUSTOMER, json=stock_payload()).status_code == 403
    assert client.get("/v1/admin/audit", headers=CUSTOMER).status_code == 403
    assert client.get("/v1/admin/audit").status_code == 401


def test_missing_admin_key_disables_mutations(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path / 'read_only.db'}", api_key="reader", admin_api_key="")
    with TestClient(app) as api:
        assert api.get("/v1/products", headers={"X-API-Key": "reader"}).status_code == 200
        assert api.put("/v1/admin/products/LGO-001/stock", headers={"X-API-Key": "reader"}, json=stock_payload()).status_code == 503


def test_database_seeding_and_listing(client):
    response = client.get("/v1/products", headers=CUSTOMER)
    assert response.status_code == 200
    assert response.json()["total"] == 18
    assert response.json()["catalog_mode"] == "FICTIONAL_DEMO"
    assert all(p["stock_quantity"] == 10 and p["version"] == 1 for p in response.json()["items"])


def test_admin_can_read_catalog(client):
    assert client.get("/v1/products", headers=ADMIN).status_code == 200


def test_product_detail(client):
    assert client.get("/v1/products/LGO-001", headers=CUSTOMER).json()["price"] == 420000
    assert client.get("/v1/products/MISSING", headers=CUSTOMER).status_code == 404


def test_search_filters_and_pagination(client):
    res = client.get("/v1/products", params={"search": "shoes", "limit": 1}, headers=CUSTOMER)
    assert res.status_code == 200
    assert res.json()["total"] >= 2
    assert len(res.json()["items"]) == 1
    res = client.get("/v1/products", params={"activity": "camping", "category": "tent"}, headers=CUSTOMER)
    assert res.status_code == 200
    assert all(p["category"] == "tent" and "camping" in p["activities"] for p in res.json()["items"])


@pytest.mark.parametrize("params", [{"limit": 101}, {"offset": -1}, {"category": "invalid"}, {"activity": "skiing"}])
def test_invalid_catalog_params(client, params):
    assert client.get("/v1/products", headers=CUSTOMER, params=params).status_code == 422


def test_recommend_budget_and_owned(client):
    request = {"activity": "hiking", "weather": "rain", "budget": 1_500_000, "owned": ["footwear"]}
    res = client.post("/v1/recommend", headers=CUSTOMER, json=request)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] <= request["budget"]
    assert data["remaining"] == request["budget"] - data["total"]
    assert not any(p["category"] == "footwear" for p in data["products"])
    assert all(p["stock_quantity"] > 0 for p in data["products"])


def test_outfit_endpoint(client):
    res = client.post("/v1/outfit", headers=CUSTOMER, json={"activity": "hiking", "weather": "cold", "budget": 2_000_000, "owned": [], "layered": True})
    assert res.status_code == 200
    assert res.json()["total"] <= 2_000_000


@pytest.mark.parametrize("payload", [
    {"activity": "skiing", "budget": 100},
    {"activity": "hiking", "budget": -5},
    {"activity": "hiking", "budget": 100, "owned": ["unknown"]},
    {"activity": "hiking", "budget": "oops"},
    {"activity": "hiking", "budget": 100, "extra_field": "not allowed"},
])
def test_bad_recommendation_request(client, payload):
    assert client.post("/v1/recommend", headers=CUSTOMER, json=payload).status_code == 422


def test_stock_change_creates_audit_and_excludes_product(client):
    request = {"activity": "hiking", "weather": "rain", "budget": 3_000_000, "owned": []}
    original = client.post("/v1/recommend", headers=CUSTOMER, json=request).json()
    sku = original["products"][0]["sku"]
    old = client.get(f"/v1/products/{sku}", headers=CUSTOMER).json()
    update = client.put(f"/v1/admin/products/{sku}/stock", headers=ADMIN, json=stock_payload(version=old["version"], amount=0, reason="Manual demo recount"))
    assert update.status_code == 200
    assert update.json()["version"] == 2
    updated = client.post("/v1/recommend", headers=CUSTOMER, json=request).json()
    assert sku not in {p["sku"] for p in updated["products"]}
    audit = client.get("/v1/admin/audit", headers=ADMIN).json()
    assert audit["total"] == 1
    entry = audit["items"][0]
    assert entry["sku"] == sku and entry["previous_quantity"] == 10 and entry["new_quantity"] == 0
    assert entry["actor"] == "demo_admin" and entry["reason"] == "Manual demo recount"
    assert "unit-admin-key" not in str(audit)


def test_stale_update_returns_409_with_no_extra_audit(client):
    assert client.put("/v1/admin/products/LGO-001/stock", headers=ADMIN, json=stock_payload(1, 4)).status_code == 200
    assert client.put("/v1/admin/products/LGO-001/stock", headers=ADMIN, json=stock_payload(1, 6)).status_code == 409
    assert client.get("/v1/admin/audit", headers=ADMIN).json()["total"] == 1
    assert client.get("/v1/products/LGO-001", headers=CUSTOMER).json()["stock_quantity"] == 4


def test_noop_does_not_create_an_audit(client):
    result = client.put("/v1/admin/products/LGO-001/stock", headers=ADMIN, json=stock_payload(1, 10))
    assert result.status_code == 200
    assert result.json()["changed"] is False
    assert client.get("/v1/admin/audit", headers=ADMIN).json()["total"] == 0


def test_reject_price_edit_and_invalid_stock(client):
    original_price = client.get("/v1/products/LGO-001", headers=CUSTOMER).json()["price"]
    bad = stock_payload(1, 2) | {"price": 5}
    assert client.put("/v1/admin/products/LGO-001/stock", headers=ADMIN, json=bad).status_code == 422
    assert client.put("/v1/admin/products/LGO-001/stock", headers=ADMIN, json=stock_payload(1, -1)).status_code == 422
    assert client.put("/v1/admin/products/MISSING/stock", headers=ADMIN, json=stock_payload(1, 2)).status_code == 404
    assert client.get("/v1/products/LGO-001", headers=CUSTOMER).json()["price"] == original_price


@pytest.mark.parametrize("payload", [
    {"stock_quantity": 2, "expected_version": 1},
    {"stock_quantity": 2, "expected_version": 1, "reason": "short"},
    {"stock_quantity": 2, "expected_version": 0, "reason": "Long enough"},
    {"stock_quantity": 2, "expected_version": 1, "reason": "   "},
])
def test_stock_requires_reason_and_version(client, payload):
    assert client.put("/v1/admin/products/LGO-001/stock", headers=ADMIN, json=payload).status_code == 422


def test_audit_filters_and_pagination(client):
    client.put("/v1/admin/products/LGO-001/stock", headers=ADMIN, json=stock_payload(1, 3))
    client.put("/v1/admin/products/LGO-002/stock", headers=ADMIN, json=stock_payload(1, 4))
    assert client.get("/v1/admin/audit", headers=ADMIN, params={"sku": "LGO-001"}).json()["total"] == 1
    assert len(client.get("/v1/admin/audit", headers=ADMIN, params={"limit": 1}).json()["items"]) == 1
    assert client.get("/v1/admin/audit", headers=ADMIN, params={"limit": 200}).status_code == 422


def test_database_persists_stock_and_audit_between_app_instances(tmp_path):
    url = f"sqlite:///{tmp_path / 'persist.db'}"
    with TestClient(create_app(database_url=url, api_key="unit-customer-key", admin_api_key="unit-admin-key")) as api:
        assert api.put("/v1/admin/products/LGO-001/stock", headers=ADMIN, json=stock_payload(1, 7)).status_code == 200
    with TestClient(create_app(database_url=url, api_key="unit-customer-key", admin_api_key="unit-admin-key")) as api:
        assert api.get("/v1/products/LGO-001", headers=CUSTOMER).json()["stock_quantity"] == 7
        assert api.get("/v1/admin/audit", headers=ADMIN).json()["total"] == 1
