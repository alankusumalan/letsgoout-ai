[README.md](https://github.com/user-attachments/files/37057312/README.md)
# LetsGoOut AI 1.0 — Outdoor Shopping Assistant

**English-first AI engineering portfolio project** | Streamlit · Python · FastAPI · SQLAlchemy · PostgreSQL · Alembic · TF-IDF retrieval · Optional Groq · Pytest · GitHub Actions

> **Portfolio demo, not a real store.** Every product, price, stock value, and guide is fictional. No checkout, payments, real-world inventory synchronization, or verified mountaineering equipment ratings exist.

## Problem

Customers need help translating a trip description, budget and equipment they already own into a sensible shopping shortlist. Retail staff also need to track inventory decisions without silently overwriting stock.

## What this application demonstrates

- **English Streamlit frontend:** conversation-style Gear Advisor, Outfit Builder, product cards, shopping list and budget check.
- **Deterministic product matching:** prices, stock filtering, already-owned categories and budgets are decided by Python, never fabricated by an LLM.
- **FastAPI REST backend:** catalog, recommendation and outfit endpoints with validation and Swagger docs.
- **SQL inventory:** SQLite for local development or PostgreSQL via Docker Compose, SQLAlchemy, and versioned Alembic migrations.
- **Role-separated demo access:** customer, operator and admin use different API keys; operators propose stock changes and admins approve or reject them.
- **Audit & concurrency checks:** successful stock changes create audit entries; stale versions are rejected.
- **Product knowledge retrieval:** TF-IDF *lexical vector* search over fictional product descriptions and curated guides; grounded answers cite source IDs, and unanswerable queries abstain. Optional Groq summarization is available in the Streamlit frontend when a protected demo key is configured. **This is not neural semantic embeddings or an independently validated safety system.**
- **Observability (demonstration):** per-route request counters, average duration and server error totals, kept only in the API process's memory.
- **Automated tests + evaluations:** Pytest, GitHub Actions, six deterministic recommendation scenarios and seven hand-written knowledge-retrieval checks.

## Important: direct upgrade from v0.4

You **do not have to install v0.5, v0.6, v0.7, v0.8 or v0.9**. Download the complete `letsgoout-ai-v10-direct-upgrade.zip`, unpack all files directly into the existing repository root, and follow [UPGRADE_GUIDE.md](UPGRADE_GUIDE.md). **Back up any local database before migrations.** The package contains both database migrations needed to bring a v0.4 schema to v1.0.

## Quick start — offline frontend

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Without Streamlit Secrets and a backend URL, it opens in **offline JSON catalog mode**; optional Groq commentary is disabled. No real inventory information is used.

## Quick start — local API

Requires Python 3.11+.

```bash
python -m pip install -r requirements-api.txt
```

Set these as *environment variables* or put them in a local `.env` and load them with your environment tool (Python commands do not automatically load `.env`):

```dotenv
LETSGOOUT_API_KEY=choose-a-long-random-customer-key
LETSGOOUT_OPERATOR_API_KEY=choose-a-DIFFERENT-operator-key
LETSGOOUT_ADMIN_API_KEY=choose-a-DIFFERENT-admin-key
DATABASE_URL=sqlite:///./letsgoout_demo.db
```

Apply database migrations **before launching** (especially when upgrading from v0.4):

```bash
python -m alembic upgrade head
python -m uvicorn backend.app:app --reload
```

Visit `http://127.0.0.1:8000/docs`. The `/health` endpoint requires no credential; protected routes use an `X-API-Key` header. Set `LETSGOOUT_API_URL` and the **customer** key `LETSGOOUT_API_KEY` privately in Streamlit Secrets to enable server-to-server requests from the frontend. Never place the admin/operator keys in a publicly accessible frontend or repository.

## Quick start — Docker and PostgreSQL

Requires Docker Compose. Copy `.env.example` to `.env` and replace all demo placeholders with strong **different** secrets. Then:

```bash
docker compose --env-file .env up --build
```

Open `http://127.0.0.1:8000/docs`. PostgreSQL runs in a Docker volume. **Do not expect data from an existing SQLite database to be moved into PostgreSQL automatically**: schema migration and cross-database data migration are different operations.

## API examples

```bash
curl http://127.0.0.1:8000/health

curl -X POST http://127.0.0.1:8000/v1/recommend \
  -H 'X-API-Key: YOUR_CUSTOMER_KEY' \
  -H 'Content-Type: application/json' \
  -d '{"activity":"hiking","weather":"rain","budget":1500000,"owned":["footwear"]}'

curl -X POST http://127.0.0.1:8000/v1/knowledge/answer \
  -H 'X-API-Key: YOUR_CUSTOMER_KEY' \
  -H 'Content-Type: application/json' \
  -d '{"query":"Is a windbreaker a rain jacket?"}'
```

See [API_REFERENCE.md](API_REFERENCE.md) for stock-approval requests and role permissions.

## Tests and offline evidence

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m scripts.evaluate --output artifacts/recommendation_evaluation.json
python -m scripts.evaluate_knowledge --output artifacts/knowledge_evaluation.json
```

**Locally verified for this package:** 120 tests passed, 1 optional PostgreSQL test skipped because a PostgreSQL service was not available in the local runtime; six of six recommendation cases and seven of seven knowledge-retrieval cases passed on their deliberately small fictional datasets. PostgreSQL integration is configured in the CI job and should be checked there **after upload**. These numbers are **not** production model accuracy or customer satisfaction rates.

## Repository structure

```text
streamlit_app.py         # English UI; offline mode or API mode
product_matcher.py       # Deterministic recommendation logic
knowledge_base.py        # Lexical TF-IDF retrieval and source-linked answers
catalog/products.json   # 18 fictional products
knowledge/guides.json    # Fictional content/gear guidance
backend/app.py           # FastAPI endpoints and approval workflow
backend/db.py            # SQLAlchemy models
backend/telemetry.py     # Ephemeral route metrics
migrations/versions/     # 0001 (v0.4->v0.5) + 0002 (approvals)
scripts/evaluate.py      # Recommendation rule checks
scripts/evaluate_knowledge.py
.github/workflows/ci.yml
Dockerfile.api
compose.yaml
```

## Read next

- [ARCHITECTURE.md](ARCHITECTURE.md): component responsibilities and data flow
- [API_REFERENCE.md](API_REFERENCE.md): all routes and credentials
- [SECURITY.md](SECURITY.md): privacy and limitations
- [PORTFOLIO_CASE_STUDY.md](PORTFOLIO_CASE_STUDY.md): business case study for international clients
- [DEMO_SCRIPT_EN.md](DEMO_SCRIPT_EN.md): short English video script
- [UPGRADE_GUIDE.md](UPGRADE_GUIDE.md): migration and one-step upgrade

## Limitations before real commercial deployment

Static API keys are **not user accounts**. The demo has no identity provider, signed user sessions, rate limiting, distributed telemetry, production secrets manager, real supplier integration, checkout, payments, genuine gear certification or load testing. An in-memory metrics endpoint cannot aggregate multiple API workers. Knowledge search is lexical, and optional LLM output must still be checked. Real product suitability and trip safety require human verification. Treat v1.0 as **portfolio-ready when independently tested**, not enterprise production-ready.
