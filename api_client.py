"""Server-to-server LetsGoOut catalog API client for Streamlit.

The API key stays in Streamlit secrets or environment, not browser JavaScript.
"""
from __future__ import annotations

from urllib.parse import urlparse

import requests


class CatalogAPIError(RuntimeError):
    """Sanitized public error; does not contain authorization headers."""


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
        raise CatalogAPIError("Invalid catalog API URL")
    if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1"}:
        raise CatalogAPIError("Use HTTPS for remotely hosted catalog API connections")
    if parsed.query or parsed.fragment or parsed.path not in {"", "/"}:
        raise CatalogAPIError("Use the API base URL without a path or query")
    return url.strip().rstrip("/")


def api_json(base_url: str, api_key: str, method: str, path: str, payload: dict | None = None) -> dict:
    if not api_key:
        raise CatalogAPIError("LETSGOOUT_API_KEY is missing")
    base = normalize_url(base_url)
    if method not in {"GET", "POST"} or not path.startswith("/v1/"):
        raise CatalogAPIError("Unsupported catalog request")
    try:
        response = requests.request(
            method, base + path,
            headers={"X-API-Key": api_key, "Accept": "application/json"},
            json=payload if method == "POST" else None,
            timeout=8,
            allow_redirects=False,
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object")
        return data
    except (requests.RequestException, ValueError) as exc:
        # Deliberately avoid exposing URL, HTTP body or secret to customers.
        raise CatalogAPIError("Catalog backend unavailable or returned an invalid response") from exc


def fetch_catalog(base_url: str, api_key: str) -> list[dict]:
    data = api_json(base_url, api_key, "GET", "/v1/products")
    items = data.get("items")
    if not isinstance(items, list) or data.get("catalog_mode") != "FICTIONAL_DEMO":
        raise CatalogAPIError("Unexpected catalog API response")
    return items


def remote_recommend(base_url: str, api_key: str, payload: dict, *, outfit: bool = False) -> dict:
    path = "/v1/outfit" if outfit else "/v1/recommend"
    result = api_json(base_url, api_key, "POST", path, payload)
    if result.get("catalog_mode") != "FICTIONAL_DEMO" or not isinstance(result.get("products"), list):
        raise CatalogAPIError("Unexpected recommendation API response")
    return result
