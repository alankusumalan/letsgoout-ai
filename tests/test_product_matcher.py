import json

import pytest

from product_matcher import (
    format_recommendation,
    infer_preferences,
    load_catalog,
    parse_budget,
    priority_categories,
    recommend,
    rupiah,
)


@pytest.fixture
def catalog():
    return load_catalog()


def test_catalog_size_and_unique_skus(catalog):
    assert len(catalog) == 18
    assert len({p["sku"] for p in catalog}) == 18


def test_rupiah():
    assert rupiah(1_500_000) == "Rp1.500.000"


@pytest.mark.parametrize("message,expected", [
    ("Budget 1,5 juta", 1_500_000),
    ("budget 2.5jt", 2_500_000),
    ("budget Rp1.200.000", 1_200_000),
    ("budget 700 ribu", 700_000),
    ("budget 850rb", 850_000),
    ("usia 25 tahun", None),
])
def test_parse_budget(message, expected):
    assert parse_budget(message) == expected


def test_extract_ownership_and_activity():
    prefs = infer_preferences("Saya mau hiking saat hujan, budget 1,5 juta. Saya sudah punya sepatu dan tas.")
    assert prefs["activity"] == "hiking"
    assert prefs["weather"] == "hujan"
    assert prefs["owned"] == {"sepatu", "tas"}
    assert prefs["budget"] == 1_500_000


def test_no_assumption_owned_from_wishlist():
    assert infer_preferences("Saya butuh sepatu dan tas")["owned"] == set()


def test_camping_detected():
    assert infer_preferences("Mau camping dua hari")["activity"] == "camping"


def test_under_budget(catalog):
    result = recommend(catalog, activity="hiking", budget=1_500_000)
    assert result["total"] <= result["budget"]
    assert result["remaining"] == result["budget"] - result["total"]
    assert sum(p["price"] for p in result["products"]) == result["total"]


def test_no_duplicate_category_or_sku(catalog):
    result = recommend(catalog, activity="camping", budget=9_999_999)
    assert len({p["category"] for p in result["products"]}) == len(result["products"])
    assert len({p["sku"] for p in result["products"]}) == len(result["products"])


def test_ignore_owned_category(catalog):
    result = recommend(catalog, activity="hiking", budget=1_500_000, owned={"sepatu"})
    assert all(p["category"] != "sepatu" for p in result["products"])


def test_compatible_only(catalog):
    result = recommend(catalog, activity="camping", budget=3_000_000)
    assert all("camping" in p["activities"] for p in result["products"])


def test_rain_prioritizes_rain_gear():
    assert priority_categories("hiking", "hujan")[:2] == ["jaket", "pelindung"]


def test_zero_budget(catalog):
    result = recommend(catalog, activity="hiking", budget=0)
    assert result["products"] == []
    assert result["remaining"] == 0


def test_low_budget_not_overflow(catalog):
    result = recommend(catalog, activity="hiking", budget=50_000)
    assert result["total"] <= 50_000


def test_unknown_activity_raises(catalog):
    with pytest.raises(ValueError):
        recommend(catalog, activity="spacewalk", budget=100_000)


def test_negative_budget_raises(catalog):
    with pytest.raises(ValueError):
        recommend(catalog, activity="hiking", budget=-1)


def test_format_contains_pricing_if_any(catalog):
    result = recommend(catalog, activity="hiking", budget=1_000_000)
    answer = format_recommendation(result)
    assert "Rp" in answer
    assert "fiktif" in answer


def test_invalid_catalog_duplicate_sku(tmp_path, catalog):
    sample = [catalog[0], catalog[0]]
    target = tmp_path / "products.json"
    target.write_text(json.dumps(sample), encoding="utf-8")
    with pytest.raises(ValueError):
        load_catalog(target)


def test_invalid_catalog_negative_price(tmp_path, catalog):
    sample = [{**catalog[0], "price": -99}]
    target = tmp_path / "products.json"
    target.write_text(json.dumps(sample), encoding="utf-8")
    with pytest.raises(ValueError):
        load_catalog(target)
