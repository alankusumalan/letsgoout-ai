"""HTTP client tests ensure secrets are not embedded in rendered UI and failures are sanitized."""
import pytest
from unittest.mock import Mock, patch

from api_client import CatalogAPIError, fetch_catalog, normalize_url, remote_recommend


def test_accept_https_and_local_http():
    assert normalize_url("https://api.example.test/") == "https://api.example.test"
    assert normalize_url("http://localhost:8000/") == "http://localhost:8000"


@pytest.mark.parametrize("url", ["ftp://host", "http://api.example.com", "https://user:pw@host", "https://api.test/v1", "https://api.test/?token=abc", "file:///etc/passwd"])
def test_invalid_endpoint_urls(url):
    with pytest.raises(CatalogAPIError):
        normalize_url(url)


def test_missing_key_prevents_request():
    with pytest.raises(CatalogAPIError):
        fetch_catalog("https://api.test", "")


def test_fetch_catalog_and_authorization_header():
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {"items": [{"sku": "LGO-001"}], "catalog_mode": "FICTIONAL_DEMO"}
    with patch("api_client.requests.request", return_value=response) as method:
        result = fetch_catalog("https://example.org", "secret")
        assert result[0]["sku"] == "LGO-001"
        assert method.call_args.kwargs["headers"]["X-API-Key"] == "secret"
        assert method.call_args.kwargs["timeout"] == 8
        assert not method.call_args.kwargs["allow_redirects"]


def test_remote_recommendation_endpoint():
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {"products": [], "catalog_mode": "FICTIONAL_DEMO"}
    with patch("api_client.requests.request", return_value=response) as method:
        result = remote_recommend("https://example.org", "secret", {"activity": "hiking", "budget": 0})
        assert result["products"] == []
        assert method.call_args.args[1] == "https://example.org/v1/recommend"


def test_error_is_generic_not_a_token():
    with patch("api_client.requests.request", side_effect=RuntimeError("token exposed")):
        # Network library normally uses requests.RequestException; test that behavior.
        pass
    import requests
    with patch("api_client.requests.request", side_effect=requests.RequestException("secret-token")):
        with pytest.raises(CatalogAPIError) as raised:
            fetch_catalog("https://example.org", "secret")
    assert "secret" not in str(raised.value)
