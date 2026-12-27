# LetsGoOut AI — Portfolio Case Study

## The business scenario
A fictional outdoor retailer needs to help visitors identify suitable product categories and build a shopping shortlist without exceeding a budget. A pure LLM chatbot might invent items or miscalculate prices; this project separates natural-language guidance from deterministic catalog operations.

## My role
**Python / AI application developer (portfolio project).** Implemented a structured catalog, preference parsing, business rules, outfit configuration, shopping list calculations, English Streamlit frontend, offline tests, and GitHub Actions CI.

## Solution architecture

- **Frontend:** Streamlit (English UI, chat, product cards, outfit builder, filters, cart).
- **Business logic:** `product_matcher.py` (categorization, weather-aware filtering, budget constraints, ownership exclusion, quantity calculations).
- **Catalog:** `catalog/products.json` with **18 fictional products** and IDR sample prices.
- **Generative AI:** Groq `openai/gpt-oss-20b` for **optional English preparation tips only**, protected by a demo password. The LLM cannot select products or change prices.
- **Quality checks:** Pytest plus GitHub Actions; six deterministic evaluation scenarios.

## Results demonstrated

- Unit tests in the provided v0.3 code: **50 passed locally**.
- Offline catalog rule-check evaluation: **6/6 passed locally**.
- Budget totals, owned-item exclusion, and catalog category matching are computed by Python.
- Rain recommendations filter out a windbreaker from the rain-shell selection.

These numbers are developer tests and rule checks, **not** sales growth, customer conversion, AI accuracy, or a production availability metric. They should be rechecked in CI after upload.

## Constraints and transparent limitations

- Fictional products and prices; no real retail inventory, payment processing or licensed product photography.
- The selection is a greedy heuristic that prioritizes categories and the least expensive compatible item—not a learned or globally optimized recommendation engine.
- No real-time weather, safety certification, size recommendations, or fit validation.
- Data persists only within the current Streamlit browser session.
- The public demo should use synthetic user prompts, not personal information.

## How I would extend it for a real client

1. Integrate the retailer's product API and verified specifications.
2. Add user accounts, privacy protections and persistent carts using PostgreSQL.
3. Add embeddings/semantic retrieval for larger product catalogs.
4. Benchmark user satisfaction, product relevance and safe recommendations against a human-labeled test set.
5. Deploy an authenticated REST backend and monitor performance, errors and costs.

## Suggested short portfolio description

**LetsGoOut AI | Python, Streamlit, Groq, Pytest, GitHub Actions**

Built an English-language outdoor shopping assistant featuring catalog-backed product matching, a budget-aware outfit planner, and an exportable shopping list. Separated deterministic pricing and product selection from optional LLM-generated guidance, with automated rule tests and CI to verify recommendation constraints. Developed as a fictional-data portfolio demonstration.
