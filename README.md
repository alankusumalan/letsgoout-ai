[README.md](https://github.com/user-attachments/files/36867430/README.md)
# LetsGoOut AI — Smart Outdoor Shopping Assistant (v0.2)

A fictional e-commerce assistant demonstrating **grounded product recommendations**, budget-aware matching, and optional LLM conversation via Groq. This is a **portfolio demo**, not a live retailer.

## Key features

- Shopping advice for hiking, camping, trail running and casual outdoor use.
- Indonesian-language chat with budget parsing (`Rp1.500.000`, `1,5 juta`).
- Filters categories already owned (for example `sudah punya sepatu`).
- Deterministic price calculations from a JSON demo catalog (18 fictional products).
- Explicitly flags categories not covered by the remaining budget.
- Optional Groq (`openai/gpt-oss-20b`) for general narrative; the model **does not** decide product prices, shopping totals, or SKU selection.
- Browse product catalog and build/download a session-only shopping list.
- Unit tests, GitHub Actions CI and secret-safe demo mode.

## Architecture

```text
Streamlit UI (streamlit_app.py)
  |  user text + sidebar preferences
  v
product_matcher.py  --> catalog/products.json
  |                        (fictional products and prices)
  | --> price-bounded recommendations and totals (authoritative)
  + --> optional Groq LLM: general narrative only
  v
Streamlit chat / session cart / JSON download
```

## Run locally

Install Python 3.11+:

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

No secrets: offline demo mode works with deterministic recommendations. To enable Groq, create `.streamlit/secrets.toml` **locally only** or use Streamlit Cloud Secrets:

```toml
GROQ_API_KEY = "your-groq-api-key"
APP_PASSWORD = "strong-demo-password"
```

Both secrets are required to enable remote LLM calls. Never commit secrets. This password is only demo access control, **not** production authentication.

## Tests

```bash
python -m pip install pytest
python -m pytest -q
```

## Example tests

> Saya pemula, ingin hiking satu hari. Budget 1,5 juta. Saya sudah punya sepatu.

> Mau camping dua hari dengan budget 2 juta. Belum punya tenda.

> Saya hiking saat hujan, budget Rp900.000. Butuh jaket dan tas.

## Limitations and next milestones

**All product data, names and prices are fictional.** No live inventory, checkout, real safety certifications, supplier validation, product photos, payment, weather data or user-specific persistence. A low-budget selection is **not** a claim that the chosen gear is sufficient or safe for a trip. The greedy matching algorithm is an interpretable baseline, not a globally optimal assortment solution.

- v0.3: Product cards with validated media assets, outfit bundling, search and filters.
- v0.4: Persistence, secure customer accounts and inventory synchronization.
- v0.5: Recommendation evaluation and RAG/semantic retrieval experiments.

## AI Engineer portfolio notes

This project demonstrates separation of deterministic business logic from probabilistic generation, catalog-grounded responses, pricing safety, testing, API integrations, and controlled use of session state.
