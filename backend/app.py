"""LetsGoOut AI 0.5: role-separated, audit-logged fictional inventory API.

This remains a portfolio demo: static credentials, no user accounts or orders.
"""
import hmac
import os
import time
import uuid
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from product_matcher import CATEGORIES, build_outfit, recommend
from knowledge_base import search_knowledge, grounded_answer
from .telemetry import RequestMetrics
from .db import Product, StockAudit, StockRequest, as_catalog_product, get_database_url, initialize_database, make_engine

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
    def validate_owned(cls, value: list[str]) -> list[str]:
        if any(item not in CATEGORIES for item in value):
            raise ValueError("An owned-item category is not recognized.")
        return value


class OutfitRequest(RecommendRequest):
    layered: bool = False


class KnowledgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=3, max_length=500)
    limit: int = Field(default=3, ge=1, le=8)


class StockReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str = Field(min_length=8, max_length=200)


class StockUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stock_quantity: int = Field(ge=0, le=100_000)
    expected_version: int = Field(ge=1)
    reason: str = Field(min_length=8, max_length=200)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 8:
            raise ValueError("Give a meaningful reason (at least 8 characters).")
        return cleaned


def create_app(
    *, database_url: str | None = None, api_key: str | None = None,
    admin_api_key: str | None = None, operator_api_key: str | None = None,
) -> FastAPI:
    db_url = database_url if database_url is not None else get_database_url()
    reader_key = api_key if api_key is not None else os.getenv("LETSGOOUT_API_KEY", "")
    admin_key = admin_api_key if admin_api_key is not None else os.getenv("LETSGOOUT_ADMIN_API_KEY", "")
    operator_key = operator_api_key if operator_api_key is not None else os.getenv("LETSGOOUT_OPERATOR_API_KEY", "")
    engine = make_engine(db_url)
    metrics = RequestMetrics()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize_database(engine)
        yield
        engine.dispose()

    app = FastAPI(
        title="LetsGoOut AI Catalog API",
        description="English-first outdoor retail demo. All items, stock, and prices are fictional.",
        version="1.0.0", lifespan=lifespan,
    )

    header_scheme = APIKeyHeader(name="X-API-Key", auto_error=False)

    @app.middleware("http")
    async def record_request(request, call_next):
        started = time.perf_counter()
        request_id = str(uuid.uuid4())
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers['X-Request-ID'] = request_id
            return response
        finally:
            # Use the route template, not the actual URL path (could contain identifiers).
            route = request.scope.get('route')
            template = getattr(route, 'path', '/unmatched')
            metrics.record(template, request.method, status, (time.perf_counter() - started) * 1000)

    def role_for_key(provided: str | None) -> str:
        # Fail closed if any configured credentials overlap across roles.
        configured = [key for key in (reader_key, operator_key, admin_key) if key]
        if len(configured) != len(set(configured)):
            raise HTTPException(503, "Conflicting API credentials: configure different keys")
        if not reader_key and not admin_key:
            raise HTTPException(503, "API authentication is not configured")
        if provided is None:
            raise HTTPException(401, "API key required")
        if admin_key and hmac.compare_digest(provided, admin_key):
            return "admin"
        if operator_key and hmac.compare_digest(provided, operator_key):
            return "operator"
        if reader_key and hmac.compare_digest(provided, reader_key):
            return "customer"
        raise HTTPException(401, "Invalid API key")

    def require_reader(provided: str | None = Depends(header_scheme)) -> str:
        return role_for_key(provided)

    def require_admin(provided: str | None = Depends(header_scheme)) -> str:
        role = role_for_key(provided)
        if not admin_key:
            raise HTTPException(503, "Admin API authentication is not configured")
        if role != "admin":
            raise HTTPException(403, "Admin permission required")
        return role

    def require_operator(provided: str | None = Depends(header_scheme)) -> str:
        role = role_for_key(provided)
        if not operator_key:
            raise HTTPException(503, 'Operator API authentication is not configured')
        if role != 'operator':
            raise HTTPException(403, 'Operator permission required')
        return role

    def db_session():
        with Session(engine) as session:
            yield session

    protected = Depends(require_reader)
    admin_only = Depends(require_admin)
    operator_only = Depends(require_operator)

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok", "service": "letsgoout-catalog-api", "version": "1.0.0"}

    @app.get("/v1/products", tags=["catalog"], dependencies=[protected])
    def list_products(
        session: Annotated[Session, Depends(db_session)],
        search: str = Query(default="", max_length=80),
        category: str | None = None,
        activity: Activity | None = None,
        limit: int = Query(default=100, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ):
        if category and category not in CATEGORIES:
            raise HTTPException(422, "Unknown category")
        stmt = select(Product).order_by(Product.sku)
        if category:
            stmt = stmt.where(Product.category == category)
        rows = session.scalars(stmt).all()
        results = [as_catalog_product(p) for p in rows]
        if activity:
            results = [p for p in results if activity in p["activities"]]
        if search.strip():
            phrase = search.strip().casefold()
            results = [p for p in results if phrase in p["name"].casefold() or phrase in p["sku"].casefold()]
        return {"items": results[offset:offset + limit], "total": len(results), "currency": "IDR", "catalog_mode": "FICTIONAL_DEMO"}

    @app.get("/v1/products/{sku}", tags=["catalog"], dependencies=[protected])
    def get_product(sku: str, session: Annotated[Session, Depends(db_session)]):
        product = session.get(Product, sku)
        if product is None:
            raise HTTPException(404, "Demo product not found")
        return as_catalog_product(product)

    def available_catalog(session: Session):
        return [as_catalog_product(p) for p in session.scalars(select(Product).where(Product.stock_quantity > 0)).all()]

    @app.post("/v1/recommend", tags=["recommendation"], dependencies=[protected])
    def recommend_products(body: RecommendRequest, session: Annotated[Session, Depends(db_session)]):
        result = recommend(available_catalog(session), activity=body.activity, weather=body.weather, budget=body.budget, owned=set(body.owned))
        result.update(inventory_mode="FICTIONAL_DEMO_STOCK", database_backend=engine.dialect.name)
        return result

    @app.post("/v1/outfit", tags=["recommendation"], dependencies=[protected])
    def build_outfit_from_catalog(body: OutfitRequest, session: Annotated[Session, Depends(db_session)]):
        result = build_outfit(available_catalog(session), activity=body.activity, weather=body.weather, budget=body.budget, owned=set(body.owned), layered=body.layered)
        result.update(inventory_mode="FICTIONAL_DEMO_STOCK", database_backend=engine.dialect.name)
        return result

    @app.put("/v1/admin/products/{sku}/stock", tags=["demo-admin"], dependencies=[admin_only])
    def set_stock(sku: str, body: StockUpdate, session: Annotated[Session, Depends(db_session)]):
        product = session.get(Product, sku)
        if product is None:
            raise HTTPException(404, "Demo product not found")
        if product.version != body.expected_version:
            raise HTTPException(409, "Stale inventory version: refresh the product")
        before_quantity = product.stock_quantity
        before_version = product.version
        if before_quantity == body.stock_quantity:
            return {"sku": sku, "stock_quantity": before_quantity, "version": before_version, "changed": False, "inventory_mode": "FICTIONAL_DEMO_STOCK"}
        product.stock_quantity = body.stock_quantity
        try:
            # Version increments on ORM flush; audit and product update are one transaction.
            session.flush()
            session.add(StockAudit(
                sku=sku, previous_quantity=before_quantity,
                new_quantity=product.stock_quantity, previous_version=before_version,
                new_version=product.version, reason=body.reason, actor="demo_admin",
            ))
            session.commit()
        except StaleDataError:
            session.rollback()
            raise HTTPException(409, "Inventory was updated concurrently: refresh and retry")
        except SQLAlchemyError:
            session.rollback()
            raise HTTPException(500, "Inventory update failed")
        return {"sku": sku, "stock_quantity": product.stock_quantity, "version": product.version, "changed": True, "inventory_mode": "FICTIONAL_DEMO_STOCK"}

    @app.get("/v1/admin/audit", tags=["demo-admin"], dependencies=[admin_only])
    def get_audit(
        session: Annotated[Session, Depends(db_session)],
        sku: str | None = Query(default=None, max_length=32),
        limit: int = Query(default=25, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ):
        stmt = select(StockAudit)
        if sku:
            stmt = stmt.where(StockAudit.sku == sku)
        total_stmt = select(func.count()).select_from(stmt.subquery())
        total = session.scalar(total_stmt) or 0
        rows = session.scalars(stmt.order_by(StockAudit.id.desc()).offset(offset).limit(limit)).all()
        return {"total": total, "items": [
            {
                "id": row.id, "sku": row.sku,
                "previous_quantity": row.previous_quantity,
                "new_quantity": row.new_quantity,
                "previous_version": row.previous_version,
                "new_version": row.new_version,
                "reason": row.reason, "actor": row.actor,
                "recorded_at": row.recorded_at.isoformat(),
            } for row in rows
        ]}

    @app.post('/v1/knowledge/search', tags=['knowledge'], dependencies=[protected])
    def knowledge_search(body: KnowledgeRequest, session: Annotated[Session, Depends(db_session)]):
        rows = [as_catalog_product(p) for p in session.scalars(select(Product)).all()]
        return {'query': body.query, 'retrieval': 'tfidf_lexical',
                'sources': search_knowledge(body.query, products=rows, limit=body.limit)}

    @app.post('/v1/knowledge/answer', tags=['knowledge'], dependencies=[protected])
    def knowledge_answer(body: KnowledgeRequest, session: Annotated[Session, Depends(db_session)]):
        rows = [as_catalog_product(p) for p in session.scalars(select(Product)).all()]
        return grounded_answer(body.query, products=rows)

    def proposal_info(row: StockRequest) -> dict:
        return {'id': row.id, 'sku': row.sku,
                'stock_quantity': row.requested_quantity,
                'expected_version': row.expected_version,
                'reason': row.reason, 'status': row.status,
                'requested_by': row.requested_by, 'reviewed_by': row.reviewed_by,
                'review_note': row.review_note,
                'created_at': row.created_at.isoformat(),
                'reviewed_at': row.reviewed_at.isoformat() if row.reviewed_at else None}

    @app.post('/v1/operator/stock-requests', tags=['inventory-approval'], dependencies=[operator_only], status_code=201)
    def propose_stock_change(body: StockUpdate, session: Annotated[Session, Depends(db_session)], sku: str = Query(..., max_length=32)):
        product = session.get(Product, sku)
        if product is None:
            raise HTTPException(404, 'Demo product not found')
        if product.version != body.expected_version:
            raise HTTPException(409, 'Stale inventory version: refresh the product')
        row = StockRequest(sku=sku, requested_quantity=body.stock_quantity,
                           expected_version=body.expected_version, reason=body.reason,
                           status='pending', requested_by='demo_operator')
        session.add(row)
        session.commit()
        session.refresh(row)
        return proposal_info(row)

    @app.get('/v1/admin/stock-requests', tags=['inventory-approval'], dependencies=[admin_only])
    def list_stock_requests(session: Annotated[Session, Depends(db_session)],
                            status: Literal['pending','approved','rejected','stale'] | None = None,
                            limit: int = Query(default=30, ge=1, le=100)):
        stmt = select(StockRequest).order_by(StockRequest.id.desc()).limit(limit)
        if status:
            stmt = stmt.where(StockRequest.status == status)
        return {'items': [proposal_info(row) for row in session.scalars(stmt).all()]}

    @app.post('/v1/admin/stock-requests/{request_id}/approve', tags=['inventory-approval'], dependencies=[admin_only])
    def approve_stock_request(request_id: int, body: StockReview, session: Annotated[Session, Depends(db_session)]):
        row = session.get(StockRequest, request_id)
        if row is None:
            raise HTTPException(404, 'Stock request not found')
        if row.status != 'pending':
            raise HTTPException(409, 'Stock request is not pending')
        product = session.get(Product, row.sku)
        if product is None:
            raise HTTPException(404, 'Demo product not found')
        if product.version != row.expected_version:
            row.status = 'stale'
            row.reviewed_by = 'demo_admin'
            row.review_note = 'Product changed after proposal; submit a new request'
            row.reviewed_at = datetime.now(timezone.utc)
            session.commit()
            raise HTTPException(409, 'Inventory changed since proposal; request marked stale')
        before_quantity, before_version = product.stock_quantity, product.version
        if product.stock_quantity != row.requested_quantity:
            product.stock_quantity = row.requested_quantity
            try:
                session.flush()
            except StaleDataError:
                session.rollback()
                raise HTTPException(409, 'Inventory was updated concurrently')
            session.add(StockAudit(
                sku=row.sku, previous_quantity=before_quantity,
                new_quantity=product.stock_quantity, previous_version=before_version,
                new_version=product.version, reason=f'Approved request #{row.id}: {row.reason}',
                actor='demo_admin_approval',
            ))
        row.status = 'approved'
        row.reviewed_by = 'demo_admin'
        row.review_note = body.note
        row.reviewed_at = datetime.now(timezone.utc)
        try:
            session.commit()
        except (StaleDataError, SQLAlchemyError):
            session.rollback()
            raise HTTPException(409, 'Inventory request approval conflicted; refresh and retry')
        return proposal_info(row)

    @app.post('/v1/admin/stock-requests/{request_id}/reject', tags=['inventory-approval'], dependencies=[admin_only])
    def reject_stock_request(request_id: int, body: StockReview, session: Annotated[Session, Depends(db_session)]):
        row = session.get(StockRequest, request_id)
        if row is None:
            raise HTTPException(404, 'Stock request not found')
        if row.status != 'pending':
            raise HTTPException(409, 'Stock request is not pending')
        row.status = 'rejected'
        row.reviewed_by = 'demo_admin'
        row.review_note = body.note
        row.reviewed_at = datetime.now(timezone.utc)
        session.commit()
        return proposal_info(row)

    @app.get('/v1/admin/metrics', tags=['observability'], dependencies=[admin_only])
    def get_metrics():
        return metrics.snapshot()

    return app


app = create_app()
