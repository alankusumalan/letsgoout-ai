# LetsGoOut AI v0.4 — Demo REST API Reference

The REST API is **English-first** and operates only on 18 fictitious products. Prices and stock quantities are **not** real retailer data.

## Authentication

- `/health` is public.
- Every `/v1/*` endpoint requires header `X-API-Key: <LETSGOOUT_API_KEY>`.
- Set `LETSGOOUT_API_KEY` to a long random secret before starting the backend.
- There is **one shared demo API key** for all routes, including the demo admin stock endpoint. This is **not** production authorization.
- Swagger UI: `http://127.0.0.1:8000/docs`. Use **Authorize** and paste the API key.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health check; no database validation |
| GET | `/v1/products` | List/search fictional products; optional `search`, `category`, `activity`, `limit`, `offset` |
| GET | `/v1/products/{sku}` | Read product data and fictional stock |
| POST | `/v1/recommend` | Choose budget-constrained products from in-stock demo catalog |
| POST | `/v1/outfit` | Choose weather/fit-based demo outfit categories |
| PUT | `/v1/admin/products/{sku}/stock` | Modify simulated stock quantity, without changing price |

Example recommendation request:

```json
{
  "activity": "hiking",
  "weather": "rain",
  "budget": 1500000,
  "owned": ["footwear"]
}
```

Example shell command (replace the placeholder API key):

```bash
curl -X POST http://127.0.0.1:8000/v1/recommend \
  -H 'X-API-Key: YOUR_LOCAL_DEMO_KEY' \
  -H 'Content-Type: application/json' \
  -d '{"activity":"hiking","weather":"rain","budget":1500000,"owned":["footwear"]}'
```

Example stock update:

```bash
curl -X PUT http://127.0.0.1:8000/v1/admin/products/LGO-003/stock \
  -H 'X-API-Key: YOUR_LOCAL_DEMO_KEY' \
  -H 'Content-Type: application/json' \
  -d '{"stock_quantity":0}'
```

A recommendation after this update excludes this SKU. Demo stock controls do **not** perform checkout, reservation or real inventory synchronization.

## Database

- Default local: `sqlite:///./letsgoout_demo.db`. It is useful for learning and persists on the local filesystem.
- PostgreSQL: set `DATABASE_URL=postgresql+psycopg://user:password@host:5432/database` and install `requirements-api.txt`.
- The database is automatically initialized with 18 fictitious products the first time the app starts. Subsequent restarts do not overwrite stock modifications.
- This is an initial learning design, not a migration-managed production schema. Use Alembic for real future schema evolution.

## Security & limitations

This API has only a simple shared demo key. It does not implement customer authentication, roles, audit logs, request quotas, TLS termination, payments, or personal-data retention policies. Do not expose it as a production backend. For remote use, deploy behind HTTPS, restrict administration to privileged roles, and rotate credentials.
