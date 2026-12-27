# Upgrade to LetsGoOut AI 0.3 — English Portfolio Edition

This release is a **complete replacement package** based on the version 0.2 starter project, not a verified patch against your live GitHub commits. Back up custom edits before replacing files.

## Replace the entire contents of these existing files

- `streamlit_app.py`
- `product_matcher.py`
- `catalog/products.json`
- `tests/test_product_matcher.py`
- `requirements.txt`
- `README.md`
- `.streamlit/config.toml`
- `.gitignore`
- `.github/workflows/ci.yml`

## Create these new files

- `requirements-dev.txt`
- `tests/test_evaluation.py`
- `scripts/__init__.py`
- `scripts/evaluate.py`
- `.env.example` (template only; do not put real secrets here)
- `UPGRADE_GUIDE.md` (this file)

## Deploy

Keep the current Streamlit Cloud deployment and its existing `GROQ_API_KEY` and `APP_PASSWORD` secrets. The main entry point is still `streamlit_app.py`. The app can also run without secrets in offline catalog mode. Groq commentary is enabled only when both secrets are set and the user enters the demo password.

Run `python -m pytest -q` and `python -m scripts.evaluate --output artifacts/evaluation.json` to verify the catalog-backed recommendation engine locally. Confirm that GitHub Actions passes after committing the changed files.
- `PORTFOLIO_CASE_STUDY.md` (English explanation of engineering decisions)
- `DEMO_SCRIPT_EN.md` (English demo narration)
