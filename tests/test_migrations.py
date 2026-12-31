"""Checks that the Alembic upgrade preserves existing v0.4 SQLite inventory."""
import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text


def config_for(url: str, monkeypatch) -> Config:
    monkeypatch.setenv("DATABASE_URL", url)
    root = Path(__file__).resolve().parents[1]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "migrations"))
    return cfg


def test_migrate_empty_sqlite(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'new.db'}"
    command.upgrade(config_for(url, monkeypatch), "head")
    engine = create_engine(url)
    assert {"products", "stock_audit", "stock_requests", "alembic_version"}.issubset(set(inspect(engine).get_table_names()))
    assert "version" in {c["name"] for c in inspect(engine).get_columns("products")}
    engine.dispose()


def test_upgrade_v04_schema_preserves_stock(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as db:
        db.execute("""CREATE TABLE products (
            sku VARCHAR(32) PRIMARY KEY, name VARCHAR(180) NOT NULL,
            category VARCHAR(40) NOT NULL, price INTEGER NOT NULL,
            activities JSON NOT NULL, features JSON NOT NULL, note TEXT NOT NULL,
            tags JSON NOT NULL, capacity_liters INTEGER, stock_quantity INTEGER NOT NULL
        )""")
        db.execute("CREATE INDEX ix_products_category ON products(category)")
        db.execute("""INSERT INTO products VALUES
        ('TEST-001','Legacy Bottle','water_bottle',90000,'[]','[]','old item','[]',NULL,7)""")
        db.commit()
    url = f"sqlite:///{path}"
    command.upgrade(config_for(url, monkeypatch), "head")
    engine = create_engine(url)
    with engine.connect() as conn:
        result = conn.execute(text("SELECT stock_quantity, version FROM products WHERE sku='TEST-001'")).one()
        assert result == (7, 1)
    assert "stock_audit" in inspect(engine).get_table_names()
    assert "stock_requests" in inspect(engine).get_table_names()
    engine.dispose()
