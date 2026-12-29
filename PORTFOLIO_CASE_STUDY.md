[PORTFOLIO_CASE_STUDY.md](https://github.com/user-attachments/files/36974794/PORTFOLIO_CASE_STUDY.md)
# LetsGoOut AI v0.4 — Portfolio Case Study

## Business context

An outdoor gear retailer needs a way to help customers shortlist products by trip activity, weather, budget, and gear they already own. Generative AI alone may produce invented prices or non-existent SKUs; therefore, price calculation and recommendation constraints must remain deterministic and testable.

## Engineering solution

1. **Conversational UI:** English-first Streamlit with gear advice, outfit construction, product browsing, and a shopping-list export.
2. **Business logic:** A deterministic Python recommender that selects compatible products and checks the budget ceiling.
3. **Backend integration:** FastAPI endpoints for listing fictional products, recommending gear, building outfits and modifying simulated stock.
4. **Persistence layer:** SQLAlchemy with SQLite for local development, PostgreSQL through a standard environment-based database URL.
5. **LLM boundary:** Groq can optionally generate preparation tips but does not control catalog SKUs, unit prices or basket totals.
6. **Testing & CI:** Tests for authentication, API response behavior, invalid input, stock-aware matching, SQLite persistence, PostgreSQL integration, and offline recommendation rule checks.

## Key design decisions

| Problem | Decision | Trade-off |
|---|---|---|
| Hallucinated prices | Database/catalog controls prices; LLM only comments | Heuristic recommendations are less flexible than end-to-end generation |
| No production database in starter | Use optional FastAPI + SQL backend | More deployment complexity |
| Demo needs to remain available | Preserve local JSON fallback in Streamlit | Product data differs between local and backend modes if admin changes demo stock |
| Out-of-stock suggestions | Exclude zero-stock SKUs in backend mode | No reservations, transaction isolation, or real stock integrations |
| API access | Shared `X-API-Key` header | Does not separate admin and customer privileges |
| International portfolio | English UI, docs, architecture notes and demo script | Fictional prices remain in IDR for a consistent sample catalog |

## Validation and honest metrics

- Automated unit and API contract tests cover catalog initialization, API key validation, request validation, pricing, budget constraints, stock filtering and persistence behavior.
- The CI pipeline is configured to test with a PostgreSQL service container.
- Six deterministic offline scenarios check recommendation rules. These are **not** ML model accuracy or commercial performance measurements.
- API latency, quality with real customer queries and workload scaling are **not yet benchmarked**.

## Limitations

All products, images/icons, specifications and stock figures are fictional. No real merchant API is connected. There is no checkout, payment processing, audit logging, RBAC, GDPR/privacy compliance assessment, rate limiting, real stock synchronization, or customer account management. No recommendations constitute certified outdoor safety advice.

## Next milestone

Add authenticated admin/editor roles, persistent inventory audit history, schema migrations, and opt-in business integrations. Make deployments reproducible and add realistic benchmarking.

**Repository:** https://github.com/alankusumalan/letsgoout-ai
