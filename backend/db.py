"""SQLAlchemy models for the fictional LetsGoOut catalog and stock audit.

Run `alembic upgrade head` before starting a server on an existing v0.4 DB.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, create_engine, inspect, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from product_matcher import load_catalog


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    sku: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    activities: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    features: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    capacity_liters: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stock_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")

    # Optimistic locking: SQLAlchemy checks the version in UPDATE statements.
    __mapper_args__ = {"version_id_col": version}


class StockAudit(Base):
    __tablename__ = "stock_audit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sku: Mapped[str] = mapped_column(String(32), ForeignKey("products.sku"), nullable=False, index=True)
    previous_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    new_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_version: Mapped[int] = mapped_column(Integer, nullable=False)
    new_version: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(200), nullable=False)
    actor: Mapped[str] = mapped_column(String(40), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///./letsgoout_demo.db")


def make_engine(url: str):
    return create_engine(url, pool_pre_ping=True)


def as_catalog_product(product: Product) -> dict[str, Any]:
    return {
        "sku": product.sku,
        "name": product.name,
        "category": product.category,
        "price": product.price,
        "activities": product.activities,
        "features": product.features,
        "note": product.note,
        "tags": product.tags,
        **({"capacity_liters": product.capacity_liters} if product.capacity_liters is not None else {}),
        "stock_quantity": product.stock_quantity,
        "version": product.version,
    }


def initialize_database(engine) -> None:
    """Create fresh demo tables; preserve existing rows and stock values.

    SQLAlchemy create_all does NOT upgrade old tables. Deliberately fail with
    an actionable error if the v0.4 SQLite/PostgreSQL schema needs migration.
    """
    inspector = inspect(engine)
    if "products" in inspector.get_table_names():
        columns = {c["name"] for c in inspector.get_columns("products")}
        if "version" not in columns:
            raise RuntimeError("Database schema is v0.4. Run: alembic upgrade head")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        if session.scalar(select(Product.sku).limit(1)) is not None:
            return
        for data in load_catalog():
            session.add(Product(
                sku=data["sku"], name=data["name"], category=data["category"],
                price=data["price"], activities=list(data["activities"]),
                features=list(data["features"]), note=data["note"],
                tags=list(data["tags"]), capacity_liters=data.get("capacity_liters"),
                stock_quantity=10, version=1,
            ))
        session.commit()


class StockRequest(Base):
    """Operator proposal reviewed by an independent demo admin credential."""
    __tablename__ = 'stock_requests'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sku: Mapped[str] = mapped_column(String(32), ForeignKey('products.sku'), nullable=False, index=True)
    requested_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_version: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default='pending')
    requested_by: Mapped[str] = mapped_column(String(40), nullable=False, default='operator')
    reviewed_by: Mapped[str | None] = mapped_column(String(40), nullable=True)
    review_note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
