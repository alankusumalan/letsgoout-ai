# Security & Privacy — Portfolio Scope

This project is **not a production e-commerce platform**.

- Fictional catalog and inventory only: no real transactions, customer profiles, payments, supplier data or personal accounts.
- Customer / operator / admin access uses three **distinct static API keys** to demonstrate role separation. This is not real user identity and does not support tenant isolation, credential rotation, expiry or account recovery.
- Never commit `.env`, `.streamlit/secrets.toml`, credentials or a copied production database. Use the placeholders in `.env.example` only as a template.
- Operator proposals do **not** mutate stock; admin approval, direct admin adjustments and version conflicts are recorded in demo audit tables. Audit rows are illustrative, not tamper-proof ledgers.
- SQLAlchemy ORM and Pydantic input validation are applied. This does not replace a security review.
- Knowledge documents are curated fictional files. Do not ingest untrusted supplier documents without additional sanitization and prompt-injection defenses.
- Optional Groq calls send the current user question and retrieved fictional passages to an external provider. Do not paste sensitive information into the public demo.
- Request metrics are single-process aggregates; not a real deployment-wide observability stack. No rate limiting or DDoS protection is implemented.
- Streamlit password protection (when configured) is a shared demo gate only; not user authentication.
- Before commercial use: add real identity provider, protected backend deployment, TLS, request-rate controls, centralized logs, encrypted secret management, backups, database permissions, tests for multiuser data access, product quality verification and an incident response plan.
