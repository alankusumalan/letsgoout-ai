# Direct Upgrade: LetsGoOut AI v0.4 → v1.0

You do **not** need to install intermediate releases. This package contains the merged code and both migrations needed to start from the **v0.4 schema**.

## 1. Back up first

- Copy any local SQLite database (`letsgoout_demo.db`) somewhere safe before running migrations.
- If using PostgreSQL already, create a database backup.
- Commit or copy local custom code changes. The ZIP intentionally **replaces** the corresponding code files.
- Never share `.env` or Streamlit secrets.

## 2. One-step code replacement

1. Download `letsgoout-ai-v10-direct-upgrade.zip`.
2. Extract it. All files in the archive are **relative to your repository root**.
3. Open your existing folder `letsgoout-ai` (clone from GitHub if needed).
4. Copy **all contents** from the extracted archive into `letsgoout-ai`, accepting replacement of matching files. **Do not nest another folder inside the repository**.
5. Confirm that these new files are now present: `knowledge_base.py`, `knowledge/guides.json`, `backend/telemetry.py`, `migrations/versions/0001_inventory_audit.py`, `migrations/versions/0002_stock_requests.py`, `tests/test_api_v10.py`, `tests/test_knowledge_base.py`, `scripts/evaluate_knowledge.py`, `ARCHITECTURE.md`, `SECURITY.md`.
6. Existing core files such as `streamlit_app.py`, `backend/app.py`, `backend/db.py`, `README.md`, `Dockerfile.api`, `.github/workflows/ci.yml` and the requirements are **entirely replaced** with v1.0 versions.
7. From the repository directory:

```bash
git add -A
git commit -m "Release LetsGoOut AI 1.0 - final portfolio edition"
git push origin main
```

If GitHub warns of a conflict, reconcile local work before pushing. **Do not force-push** over other contributors.

## 3. Python, configuration and migrations

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Create a *private* `.env` from `.env.example`, then set the three different keys in your environment (in PowerShell use `$env:VARIABLE = "value"`; in bash use `export VARIABLE=value`). Set `DATABASE_URL` to the database you intend to upgrade. A plain local install defaults to `sqlite:///./letsgoout_demo.db`.

```bash
python -m alembic upgrade head
python -m uvicorn backend.app:app --reload
```

For PostgreSQL Docker Compose, use `docker compose --env-file .env up --build`; the API container runs migrations automatically. Do **not** switch from your old SQLite database to PostgreSQL and expect stock values to follow automatically.

## 4. Frontend

```bash
streamlit run streamlit_app.py
```

- No backend URL: frontend stays in local JSON demo mode.
- Configured `LETSGOOUT_API_URL` + customer key: frontend reads catalog and recommendations from FastAPI.
- Never put operator/admin keys in Streamlit Secrets.
- Optional `GROQ_API_KEY` + `APP_PASSWORD` enables constrained Groq commentary.

## 5. Essential acceptance checks

1. `/health` returns version `1.0.0`.
2. `/docs` loads and `GET /v1/products` returns the fictional catalog with customer key.
3. Budget-limited recommendations exclude already-owned footwear and stock-zero SKUs.
4. `POST /v1/knowledge/answer` returns cited demo source IDs for windbreaker/rain questions.
5. Customer key is rejected with `403` on admin and operator routes.
6. Operator proposes a stock change (201, pending); admin approval writes audit and changes the demo stock.
7. A stale proposal yields `409` and does not overwrite newer stock.
8. `python -m pytest -q` passes (the PostgreSQL-only test may skip locally).
9. GitHub Actions runs PostgreSQL test, recommendation checks and knowledge retrieval evaluation.
10. English Streamlit UI and shopping list still work without an external backend.

## Troubleshooting

- `Database schema is v0.4`: run `python -m alembic upgrade head` against the **same** `DATABASE_URL` used by FastAPI.
- `503 Conflicting API credentials`: configure different customer, operator and admin keys.
- `401/403`: verify header and the role for that endpoint.
- `409`: refresh product version and submit a fresh stock proposal.
- Frontend cannot reach localhost from Streamlit Cloud: use a securely deployed HTTPS backend URL; the offline JSON mode works as a fallback when the backend URL is **unset**, not when it is configured but unreachable.
