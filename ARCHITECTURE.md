# Architecture — LetsGoOut AI 1.0

```mermaid
flowchart TD
    U[English Streamlit UI] -->|offline mode| C[JSON Catalog]
    U -->|server-side HTTPS / Customer Key| API[FastAPI]
    U -->|optional Groq LLM commentary| G[Groq API]
    API --> REC[Python Recommendation Engine]
    API --> KNOW[TF-IDF Lexical Knowledge Retrieval]
    KNOW --> K[Curated Demo Guides]
    API --> DB[(SQLite local / PostgreSQL Docker)]
    OP[Operator API key] -->|Propose stock change| API
    ADM[Admin API key] -->|Approve / reject| API
    DB --> AUD[Stock Audit & Request History]
    CI[GitHub Actions] --> TEST[Pytest / Offline Evaluations]
```

## Trust boundaries

1. Only the Python recommendation engine calculates products and prices, not the LLM.
2. UI only holds the customer key. Operator and admin keys remain backend-only.
3. Admin/operator actions are validated and version checked before inventory mutation.
4. Knowledge outputs identify the fictional sources and abstain when retrieval fails.
5. Optional Groq summary is restricted to retrieved sources but is still subject to model error; never treat as certified product suitability.
6. Request metrics exclude bodies and credentials and are not shared across workers.

## Database lifecycle

`alembic upgrade head` advances v0.4 products schema through migration `0001_inventory_audit` and adds `0002_stock_requests`. For PostgreSQL Compose, migrations run before the API starts. Existing SQLite stock rows are retained within the **same database**; moving across database products needs a separate data export/import.
