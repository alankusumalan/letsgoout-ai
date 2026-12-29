"""LetsGoOut AI 0.4: authenticated, database-backed demo catalog API.

No order placement, payment, customer records, or real availability data.
"""

import hmac
import os
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from product_matcher import CATEGORIES, build_outfit, recommend
from .db import Product, as_catalog_product, get_database_url, initialize_database, make_engine


Activity = Literal["hiking", "camping", "trail_running", "city_walk"]
Weather = Literal["normal", "rain", "cold"]


class RecommendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    activity: Activity
    weather: Weather = "normal"
    budget: int = Field(ge=0, le=50_000_000)
    owned: list[str] = Field(default_factory=list, max_length=15)

    @field_validator("owned")
    @classmethod
    def check_categories(cls, value: list[str]) -> list[str]:
        if any(item not in CATEGORIES for item in value):
            raise ValueError("An owned-item category is not recognized.")
        return value


class OutfitRequest(RecommendRequest):
    layered: bool = False


class StockUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stock_quantity: int = Field(ge=0, le=100_000)


def create_app(*, database_url: str | None = None, api_key: str | None = None) -> FastAPI:
    db_url = database_url if database_url is not None else get_database_url()
    required_key = api_key if api_key is not None else os.getenv("LETSGOOUT_API_KEY", "")
    engine = make_engine(db_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize_database(engine)
        yield
        engine.dispose()

    app = FastAPI(
        title="LetsGoOut AI Catalog API",
        description="English-first, fictional outdoor retail API. Prices, stock and products are demo-only.",
        version="0.4.0",
        lifespan=lifespan,
    )

    api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

    def require_api_key(provided_key: str | None = Depends(api_key_header)) -> None:
        # Missing server configuration must never silently make endpoints public.
        if not required_key:
            raise HTTPException(status_code=503, detail="API authentication is not configured")
        if provided_key is None or not hmac.compare_digest(provided_key, required_key):
            raise HTTPException(status_code=401, detail="Invalid API key")

    def db_session():
        with Session(engine) as session:
            yield session

    Protected = Depends(require_api_key)

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok", "service": "letsgoout-catalog-api", "version": "0.4.0"}

    @app.get("/v1/products", tags=["catalog"], dependencies=[Protected])
    def list_products(
        session: Annotated[Session, Depends(db_session)],
        search: str = Query(default="", max_length=80),
        category: str | None = None,
        activity: Activity | None = None,
        limit: int = Query(default=100, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ):
        if category and category not in CATEGORIES:
            raise HTTPException(status_code=422, detail="Unknown category")
        stmt = select(Product).order_by(Product.sku)
        if category:
            stmt = stmt.where(Product.category == category)
        # Filter with plain Python after retrieval so the JSON activity
        # semantics remain consistent between SQLite and PostgreSQL.
        rows = session.scalars(stmt).all()
        results = [as_catalog_product(p) for p in rows]
        if activity:
            results = [p for p in results if activity in p["activities"]]
        if search.strip():
            query = search.strip().casefold()
            results = [p for p in results if query in p["name"].casefold() or query in p["sku"].casefold()]
        return {"items": results[offset:offset + limit], "total": len(results), "currency": "IDR", "catalog_mode": "FICTIONAL_DEMO"}

    @app.get("/v1/products/{sku}", tags=["catalog"], dependencies=[Protected])
    def get_product(sku: str, session: Annotated[Session, Depends(db_session)]):
        product = session.get(Product, sku)
        if product is None:
            raise HTTPException(status_code=404, detail="Demo product not found")
        return as_catalog_product(product)

    def available_catalog(session: Session):
        rows = session.scalars(select(Product).where(Product.stock_quantity > 0)).all()
        return [as_catalog_product(p) for p in rows]

    @app.post("/v1/recommend", tags=["recommendation"], dependencies=[Protected])
    def recommend_products(body: RecommendRequest, session: Annotated[Session, Depends(db_session)]):
        # All prices come from SQL rows, never from user text or an LLM.
        products = available_catalog(session)
        result = recommend(products, activity=body.activity, weather=body.weather, budget=body.budget, owned=set(body.owned))
        result["inventory_mode"] = "FICTIONAL_DEMO_STOCK"
        result["database_backend"] = engine.dialect.name
        return result

    @app.post("/v1/outfit", tags=["recommendation"], dependencies=[Protected])
    def build_outfit_from_catalog(body: OutfitRequest, session: Annotated[Session, Depends(db_session)]):
        products = available_catalog(session)
        result = build_outfit(products, activity=body.activity, weather=body.weather, budget=body.budget, owned=set(body.owned), layered=body.layered)
        result["inventory_mode"] = "FICTIONAL_DEMO_STOCK"
        result["database_backend"] = engine.dialect.name
        return result

    @app.put("/v1/admin/products/{sku}/stock", tags=["demo-admin"], dependencies=[Protected])
    def set_stock(sku: str, body: StockUpdate, session: Annotated[Session, Depends(db_session)]):
        product = session.get(Product, sku)
        if product is None:
            raise HTTPException(status_code=404, detail="Demo product not found")
        product.stock_quantity = body.stock_quantity
        session.commit()
        session.refresh(product)
        return {"sku": sku, "stock_quantity": product.stock_quantity, "inventory_mode": "FICTIONAL_DEMO_STOCK"}

    return app


app = create_app()
