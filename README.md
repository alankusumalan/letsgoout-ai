[README.md](https://github.com/user-attachments/files/36974778/README.md)
# 🏕️ LetsGoOut AI — Outdoor Shopping Assistant (v0.4)

> **English-first AI Engineering / Backend Integration Portfolio**  
> **Problem:** Customers need practical outdoor equipment and clothing recommendations that respect their budget and already-owned items.  
> **Solution:** A conversational Streamlit app connected to a deterministic Python recommender; optionally a FastAPI + SQL database-backed demo catalog.

[GitHub repository](https://github.com/alankusumalan/letsgoout-ai) · [Portfolio case study](PORTFOLIO_CASE_STUDY.md) · [API reference](API_REFERENCE.md) · [English demo script](DEMO_SCRIPT_EN.md)

## What is new in v0.4?

- **FastAPI REST backend:** product browsing, recommendation, outfit selection and fictional-stock updates.
- **Relational database:** SQLAlchemy 2, SQLite locally, PostgreSQL supported through `DATABASE_URL`.
- **Optional Streamlit integration:** connect to the backend server-to-server using private API credentials; the existing offline JSON catalog still works.
- **Stock-aware matching:** products with zero *demo stock* are excluded from backend recommendations.
- **Security fundamentals:** shared `X-API-Key` authentication, strict JSON request validation, input constraints, and no public mutation of prices.
- **Backend testing:** API contracts, SQLite persistence, PostgreSQL integration in CI, previous recommendation tests and six offline rule scenarios.
- **Docker Compose demo:** run API and PostgreSQL together on your own computer.

## Architecture

```text
                       Outdoor shopper
                              |
                 English Streamlit frontend
                    /                 \
      Offline fallback               API mode (opt-in)
       JSON catalog                       |
           |                       HTTP + X-API-Key
   Python matching engine                 |
           |                      FastAPI backend
           |                       /           \
           |                recommendation    SQLAlchemy
           |                     engine            |
           |                              SQLite / PostgreSQL
           \______________________/__________________/
                          |
                 SKU + price decisions
                          |
          Optional Groq LLM: preparation tips only
```

**Important:** this is a **fictional retail demonstration**, not a real store. Stock counts, pricing and product attributes are invented; no payment, checkout, order, reservation or customer identity records are stored. The recommendation algorithm is a deterministic greedy heuristic, not trained ML and not guaranteed to produce the optimal basket or a complete safety kit.

## 1. Run the existing Streamlit demo (no backend necessary)

Python 3.11+ is recommended.

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

The app runs from `catalog/products.json` automatically. All main UI labels, the demo text, the README and the case study are in English. `GROQ_API_KEY` and `APP_PASSWORD` are optional: both must be set to enable Groq commentary. Never commit `.streamlit/secrets.toml` or `.env`.

## 2. Run FastAPI locally with SQLite

```bash
python -m pip install -r requirements-api.txt
```

Set a strong temporary API key privately in your terminal:

macOS / Linux:

```bash
export LETSGOOUT_API_KEY='replace-with-a-random-local-demo-key'
python -m uvicorn backend.app:app --reload
```

Windows PowerShell:

```powershell
$env:LETSGOOUT_API_KEY = 'replace-with-a-random-local-demo-key'
python -m uvicorn backend.app:app --reload
```

Open `http://127.0.0.1:8000/docs`. Use **Authorize** in Swagger UI and paste the `LETSGOOUT_API_KEY`. You can call `GET /v1/products`, `POST /v1/recommend` and `POST /v1/outfit`. The local SQLite database is automatically initialized with **18 fictional items** and default stock of **10 demo units** each.

Example:

```json
{
  "activity": "hiking",
  "weather": "rain",
  "budget": 1500000,
  "owned": ["footwear"]
}
```

## 3. Optional: connect Streamlit to FastAPI

If both apps run on the **same computer**, add this to private `.streamlit/secrets.toml` (never commit it):

```toml
LETSGOOUT_API_URL = "http://127.0.0.1:8000"
LETSGOOUT_API_KEY = "replace-with-the-same-API-key"
```

Start Uvicorn in one terminal and `streamlit run streamlit_app.py` in another. The sidebar will show **Catalog: FastAPI + SQL**.

When Streamlit runs on **Streamlit Community Cloud**, `127.0.0.1` refers to Streamlit's own cloud instance, **not your computer**. To use a separately deployed backend, configure an accessible **HTTPS** `LETSGOOUT_API_URL` and a matching private `LETSGOOUT_API_KEY` in Streamlit Cloud Secrets. Do not paste keys into client-visible UI or GitHub. If no backend URL is configured, the hosted Streamlit demo stays in offline JSON mode. Local files on Streamlit Community Cloud are not reliable permanent storage.

## 4. Run the database API on Docker Compose with PostgreSQL

**Requires Docker Desktop/Engine on your own machine.** Copy `.env.example` to `.env`, replace `LETSGOOUT_API_KEY` and `POSTGRES_PASSWORD` with private local demo values, then run:

```bash
docker compose up --build
```

API docs: `http://127.0.0.1:8000/docs`. Compose starts an isolated Postgres container; the API binds only to `127.0.0.1:8000` by default. The PostgreSQL database uses a Docker volume; it is local, not a managed cloud database. If your password contains URL-special characters, percent-encode them in `DATABASE_URL` or use suitable URL construction in a production deployment.

## 5. Tests and evaluation

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m scripts.evaluate --output artifacts/evaluation.json
```

The original six offline scenarios test invariants such as budget ceilings, weather rules and already-owned products. These checks **are not LLM accuracy, conversion, or customer-satisfaction metrics**. GitHub Actions also starts PostgreSQL and runs database integration tests in a temporary CI container.

## 6. Practical Upwork demo flow

1. Open the English Streamlit demo and describe a rainy day hike within a budget.
2. Explain that the LLM does not set prices or SKUs; Python owns pricing and product-selection logic.
3. Show Swagger API docs with authenticated `GET /v1/products`.
4. Send a recommendation to `POST /v1/recommend`, showing deterministic results.
5. Set one fictional SKU to `stock_quantity = 0`, then show that backend recommendations exclude it.
6. Show PostgreSQL test output and GitHub Actions status; clarify that PostgreSQL is tested in CI, not necessarily deployed as a public service.

## Security and realistic limitations

- **One shared demo API key** is not full identity/role-based authorization. Admin and regular API calls currently share a key; this design is deliberately **not production-ready**.
- No rate limiting, tenant isolation, audit log, user accounts, payment security, checkout or real-time inventory synchronization.
- The demo's optional Groq call sends customer text to an external model. Use fictional or non-sensitive text; do not collect real customer PII.
- Neither local SQLite nor PostgreSQL in Docker Compose is a public managed production database. On Streamlit Community Cloud, local files may be deleted during a restart.
- No equipment is claimed to meet certified waterproofing or safety requirements; recommendations require real-world fit and trip checks.
- Running SQL migration via `create_all` is a learning convenience. A production system needs migrations (e.g., Alembic), backups and access control.

## What's next (v0.5)

- Role-based admin authentication, audit logging and migrations.
- Background/batch recommendations and connector ingestion from a real merchant API (with proper authorization).
- Deeper evaluation (edge cases, quality metrics, latency, failure modes).

**Maintainer:** [@alankusumalan](https://github.com/alankusumalan)
