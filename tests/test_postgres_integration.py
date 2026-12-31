"""Optional PostgreSQL test: requires TEST_POSTGRES_URL in CI."""
import os

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app


def test_postgres_stock_and_audit_roundtrip():
    url = os.getenv("TEST_POSTGRES_URL", "")
    if not url:
        pytest.skip("Set TEST_POSTGRES_URL to test PostgreSQL integration")
    assert url.startswith("postgresql+psycopg://")
    app = create_app(database_url=url, api_key="pg-customer-key", admin_api_key="pg-admin-key")
    customer = {"X-API-Key": "pg-customer-key"}
    admin = {"X-API-Key": "pg-admin-key"}
    with TestClient(app) as client:
        assert client.get("/v1/products", headers=customer).json()["total"] == 18
        before = client.get("/v1/products/LGO-001", headers=customer).json()
        try:
            update = client.put("/v1/admin/products/LGO-001/stock", headers=admin, json={
                "stock_quantity": before["stock_quantity"] + 1,
                "expected_version": before["version"],
                "reason": "PostgreSQL CI test",
            })
            assert update.status_code == 200, update.text
            assert client.get("/v1/admin/audit", headers=admin, params={"sku": "LGO-001"}).json()["total"] >= 1
        finally:
            now = client.get("/v1/products/LGO-001", headers=customer).json()
            client.put("/v1/admin/products/LGO-001/stock", headers=admin, json={
                "stock_quantity": before["stock_quantity"],
                "expected_version": now["version"],
                "reason": "Restore demo stock after CI",
            })
