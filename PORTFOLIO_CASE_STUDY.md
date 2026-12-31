# Case Study — LetsGoOut AI 1.0

**Project type:** AI-assisted retail recommendation and inventory API, using wholly fictional data.

## Business problem

Outdoor customers often describe their trip needs in conversational terms and may not know which gear categories to consider. Retail staff also need traceability when stock figures are revised.

## Approach

1. Collect the activity, weather scenario, budget and already-owned categories.
2. Use deterministic Python constraints to select only suitable fictional catalog entries within the requested budget. The model is **not trained** and does not certify gear safety.
3. Present the output through an English Streamlit frontend. Optional Groq provides commentary without authority to choose products or set prices.
4. Provide FastAPI endpoints for external integrations, SQLAlchemy persistence, PostgreSQL support and migrations.
5. Add operator stock-change requests, admin approvals, version checks, audit entries and role-separated demo keys.
6. Add a grounded product-knowledge assistant using lexical TF-IDF vectors over fictional product records and curated documents; cite retrieved source IDs and abstain on unsupported queries.
7. Add offline recommendation and retrieval evaluations, pytest tests, and GitHub Actions.

## Why this design

- **Grounding and price integrity:** avoid LLM-invented SKUs and costs.
- **Explainability:** deterministic product-selection rules are inspectable and testable.
- **Human control:** demo inventory changes can require independent approval.
- **Portability:** Streamlit can run offline for a recruiter demo; API can run against local SQLite or Docker PostgreSQL.
- **Honest evidence:** fail conditions and deployment limitations are documented.

## Verifiable local evaluation for v1.0 package

- **120 Pytest tests passed; 1 PostgreSQL-specific test skipped locally** because a PostgreSQL service was unavailable.
- **6/6 deterministic recommendation test scenarios passed** (budget, exclusions, weather, category behavior) on fictional data.
- **7/7 fixed retrieval/abstention queries passed**, checking whether expected product/guide source IDs appeared in top-3 and whether unsupported terms abstained.
- PostgreSQL integration is configured in GitHub Actions; **do not describe the hosted CI or live API as passing until it is verified after pushing**.
- The evaluation dataset is very small and synthetic, not a measured real-customer performance rate.

## Tech stack

Python · Streamlit · FastAPI · SQLAlchemy · Alembic · SQLite/PostgreSQL · TF-IDF lexical retrieval · Optional Groq LLM · Pytest · GitHub Actions · Docker Compose

## Limitations and follow-up work

Static credentials are only a demo of RBAC-like access checks, not real user authentication. No checkout, payments, real SKU feed, semantic embedding service, distributed metrics or real supplier certification. Before a live retail rollout, add an identity provider, stronger deployment controls, real product documentation, and larger evaluation datasets.

## Interview discussion points

- Why deterministic recommendation rules are appropriate for validated prices and budgets.
- How retrieval citations help constrain language-model answers.
- How optimistic inventory versioning prevents stale updates.
- Why Alembic migrations are essential when moving from v0.4 to v1.0.
- Which additional controls would be necessary to launch for a real customer.
