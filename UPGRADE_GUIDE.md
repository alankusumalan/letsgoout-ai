[UPGRADE_GUIDE.md](https://github.com/user-attachments/files/36974834/UPGRADE_GUIDE.md)
# Upgrade from LetsGoOut AI 0.3 to 0.4

Keep your existing repository: `alankusumalan/letsgoout-ai`. All UI text and documentation remain **English**.

## Replace entire contents

- `streamlit_app.py`
- `README.md`
- `PORTFOLIO_CASE_STUDY.md`
- `DEMO_SCRIPT_EN.md`
- `UPGRADE_GUIDE.md`
- `requirements.txt`
- `requirements-dev.txt`
- `.env.example`
- `.gitignore`
- `.github/workflows/ci.yml`
- `scripts/evaluate.py`

## Create new files

- `api_client.py`
- `backend/__init__.py`
- `backend/app.py`
- `backend/db.py`
- `requirements-api.txt`
- `tests/test_backend_api.py`
- `tests/test_api_client.py`
- `tests/test_postgres_integration.py`
- `API_REFERENCE.md`
- `Dockerfile.api`
- `compose.yaml`
- `.dockerignore`

## Leave unchanged

- `product_matcher.py`
- `catalog/products.json`
- `tests/test_product_matcher.py`
- `tests/test_evaluation.py`
- `scripts/evaluate.py`
- `scripts/__init__.py`
- `.streamlit/config.toml`

The existing Streamlit app **keeps using local JSON** unless you explicitly configure both `LETSGOOUT_API_URL` and `LETSGOOUT_API_KEY`.

## Test locally

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m uvicorn backend.app:app --reload
```

For a locally running backend, set `LETSGOOUT_API_KEY` privately in the terminal environment before starting Uvicorn. The backend database defaults to a local SQLite file. Visit `http://127.0.0.1:8000/docs`, use **Authorize**, and try `/v1/products` or `/v1/recommend`.

See `README.md` for Docker Compose + PostgreSQL, Streamlit client settings and the full rollout guide.
