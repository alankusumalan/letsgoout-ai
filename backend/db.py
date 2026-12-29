"""SQLAlchemy models, conversion and demo catalog seeding.

SQLite is used for local development by default. Set DATABASE_URL to
postgresql+psycopg://... for a real PostgreSQL database.
"""
from __future__ import annotations

import os
from typing import Any

from sqlalchemy import JSON, Integer, String, Text, create_engine, select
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


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///./letsgoout_demo.db")


def make_engine(url: str):
    # SQLite files cannot be shared across connections in every test environment;
    # SQLAlchemy handles the appropriate pool for the supplied URL.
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
    }


def initialize_database(engine) -> None:
    """Create tables and seed only when empty; never overwrite demo stock changes."""
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        if session.scalar(select(Product.sku).limit(1)) is not None:
            return
        for data in load_catalog():
            session.add(
                Product(
                    sku=data["sku"],
                    name=data["name"],
                    category=data["category"],
                    price=data["price"],
                    activities=list(data["activities"]),
                    features=list(data["features"]),
                    note=data["note"],
                    tags=list(data["tags"]),
                    capacity_liters=data.get("capacity_liters"),
                    stock_quantity=10,
                )
            )
        session.commit()
