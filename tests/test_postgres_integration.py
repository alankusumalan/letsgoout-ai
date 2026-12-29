"""Optional PostgreSQL integration test, run by GitHub Actions service container.

Only uses the explicitly supplied TEST_POSTGRES_URL (never DATABASE_URL).
"""
import os

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app


def test_postgres_catalog_and_stock_roundtrip():
    url = os.getenv("TEST_POSTGRES_URL", "")
    if not url:
        pytest.skip("Set TEST_POSTGRES_URL to test PostgreSQL integration")
    assert url.startswith("postgresql+psycopg://"), "Test URL must be PostgreSQL via psycopg"
    app = create_app(database_url=url, api_key="pg-test-only-secret")
    headers = {"X-API-Key": "pg-test-only-secret"}
    with TestClient(app) as client:
        listing = client.get("/v1/products", headers=headers)
        assert listing.status_code == 200
        assert listing.json()["total"] == 18
        sku = "LGO-001"
        original = client.get(f"/v1/products/{sku}", headers=headers).json()["stock_quantity"]
        try:
            updated = client.put(f"/v1/admin/products/{sku}/stock", json={"stock_quantity": 0}, headers=headers)
            assert updated.status_code == 200
            assert client.get(f"/v1/products/{sku}", headers=headers).json()["stock_quantity"] == 0
        finally:
            client.put(f"/v1/admin/products/{sku}/stock", json={"stock_quantity": original}, headers=headers)
