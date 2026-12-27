"""Tests for the deterministic product and budget engine."""
import json

import pytest

from product_matcher import (
    build_outfit,
    cart_total,
    compatible_products,
    format_idr,
    format_recommendation,
    infer_preferences,
    load_catalog,
    parse_budget,
    priority_categories,
    recommend,
)


@pytest.fixture
def products():
    return load_catalog()


def test_catalog_has_18_unique_products(products):
    assert len(products) == 18
    assert len({p["sku"] for p in products}) == 18


@pytest.mark.parametrize("text, expected", [
    ("budget 1.5 million", 1_500_000),
    ("My budget is 1,5 juta", 1_500_000),
    ("I can spend 750k", 750_000),
    ("IDR 1,200,000", 1_200_000),
    ("Rp1.200.000", 1_200_000),
    ("budget 400000", 400_000),
    ("my age is 25", None),
    ("for 3 days", None),
])
def test_budget_parser(text, expected):
    assert parse_budget(text) == expected


def test_currency_formatter():
    assert format_idr(1_500_000) == "IDR 1,500,000"


def test_parse_rain_and_owned_boots():
    result = infer_preferences("Rainy day hiking. Budget 1.5 million. I already have boots.")
    assert result["activity"] == "hiking"
    assert result["weather"] == "rain"
    assert result["owned"] == {"footwear"}
    assert result["budget"] == 1_500_000


def test_ownership_multiple_categories():
    assert infer_preferences("I already have shoes and a backpack, but need a jacket")["owned"] == {"footwear", "backpack"}


def test_no_false_ownership_from_wishlist():
    assert infer_preferences("I need shoes and a backpack")["owned"] == set()


def test_no_false_ownership_from_no_gear():
    assert infer_preferences("I have no boots")["owned"] == set()


def test_trail_running_detected():
    assert infer_preferences("I am going trail running")["activity"] == "trail_running"


def test_camping_detected():
    assert infer_preferences("Planning a camping trip")["activity"] == "camping"


def test_city_walk_detected():
    assert infer_preferences("We are doing a city walk")["activity"] == "city_walk"


def test_cold_detected():
    assert infer_preferences("A cold hike")["weather"] == "cold"


def test_rain_gear_priority():
    assert priority_categories("hiking", "rain")[:2] == ["outerwear", "rain_protection"]


def test_rain_never_selects_windbreaker_as_shell(products):
    items = compatible_products(products, "outerwear", "hiking", "rain")
    assert items
    assert all("light_rain" in p["tags"] for p in items)
    assert "LGO-004" not in {p["sku"] for p in items}


def test_dry_weather_can_show_windbreaker(products):
    skus = {p["sku"] for p in compatible_products(products, "outerwear", "hiking", "normal")}
    assert "LGO-004" in skus


@pytest.mark.parametrize("activity", ["hiking", "camping", "trail_running", "city_walk"])
def test_recommendations_never_exceed_budget(products, activity):
    result = recommend(products, activity=activity, weather="rain", budget=1_500_000)
    assert 0 <= result["total"] <= 1_500_000
    assert result["remaining"] == 1_500_000 - result["total"]
    assert result["total"] == sum(p["price"] for p in result["products"])
    assert all(activity in p["activities"] for p in result["products"])


def test_no_repeat_category(products):
    result = recommend(products, activity="camping", budget=3_000_000)
    categories = [p["category"] for p in result["products"]]
    assert len(categories) == len(set(categories))


def test_owned_footwear_excluded(products):
    r = recommend(products, activity="hiking", weather="rain", budget=1_500_000, owned={"footwear"})
    assert all(p["category"] != "footwear" for p in r["products"])
    assert r["total"] <= r["budget"]


def test_zero_budget_no_products(products):
    result = recommend(products, activity="hiking", budget=0)
    assert result["products"] == [] and result["remaining"] == 0


@pytest.mark.parametrize("bad_budget", [-1, True, 1.5, "500000"])
def test_reject_bad_budget(products, bad_budget):
    with pytest.raises(ValueError):
        recommend(products, activity="hiking", budget=bad_budget)


def test_reject_unknown_activity(products):
    with pytest.raises(ValueError):
        recommend(products, activity="skydiving", budget=1_500_000)


def test_reject_unknown_owned_category(products):
    with pytest.raises(ValueError):
        recommend(products, activity="hiking", budget=100, owned={"spacesuit"})


def test_low_budget_explains_missing_items(products):
    r = recommend(products, activity="hiking", budget=100_000)
    assert r["uncovered_categories"]
    assert r["total"] <= 100_000
    assert "Outside this budget" in format_recommendation(r)


def test_outfit_rain_includes_shell(products):
    outfit = build_outfit(products, activity="hiking", weather="rain", budget=2_000_000)
    outerwear = [p for p in outfit["products"] if p["category"] == "outerwear"]
    assert len(outerwear) == 1
    assert "light_rain" in outerwear[0]["tags"]
    assert outfit["all_categories_covered"]


def test_outfit_does_not_rebuy_owned_shoes(products):
    outfit = build_outfit(products, activity="hiking", weather="rain", budget=1_200_000, owned={"footwear"})
    assert all(p["category"] != "footwear" for p in outfit["products"])


def test_cold_outfit_includes_midlayer(products):
    outfit = build_outfit(products, activity="hiking", weather="cold", budget=2_000_000)
    assert "midlayer" in {p["category"] for p in outfit["products"]}


def test_outfit_expanded_includes_more_layers(products):
    basic = build_outfit(products, activity="hiking", weather="normal", budget=3_000_000, layered=False)
    expanded = build_outfit(products, activity="hiking", weather="normal", budget=3_000_000, layered=True)
    assert len(expanded["requested_categories"]) > len(basic["requested_categories"])


def test_outfit_low_budget_marks_missing(products):
    outfit = build_outfit(products, activity="hiking", weather="rain", budget=1)
    assert not outfit["all_categories_covered"]
    assert outfit["missing_budget"]


def test_outfit_missing_catalog_does_not_claim_success(products):
    outfit = build_outfit(products, activity="city_walk", weather="normal", budget=2_000_000)
    assert "bottoms" in outfit["missing_catalog"]
    assert not outfit["all_categories_covered"]


def test_cart_total_with_quantities(products):
    by_sku = {p["sku"]: p for p in products}
    cart = {"LGO-003": 2, "LGO-005": 1}
    assert cart_total(cart, products) == by_sku["LGO-003"]["price"] * 2 + by_sku["LGO-005"]["price"]


@pytest.mark.parametrize("cart", [{"unknown": 1}, {"LGO-003": 0}, {"LGO-003": 21}, {"LGO-003": True}])
def test_invalid_cart_rejected(products, cart):
    with pytest.raises(ValueError):
        cart_total(cart, products)


def test_duplicate_sku_catalog_rejected(tmp_path, products):
    path = tmp_path / "products.json"
    path.write_text(json.dumps([products[0], products[0]]), encoding="utf-8")
    with pytest.raises(ValueError):
        load_catalog(path)


def test_negative_price_catalog_rejected(tmp_path, products):
    path = tmp_path / "products.json"
    path.write_text(json.dumps([{**products[0], "price": -1}]), encoding="utf-8")
    with pytest.raises(ValueError):
        load_catalog(path)


def test_day_hike_does_not_choose_12_liter_city_pack(products):
    backpacks = compatible_products(products, "backpack", "hiking", "normal")
    assert backpacks
    assert all(p["capacity_liters"] >= 18 for p in backpacks)
    assert "LGO-016" not in {p["sku"] for p in backpacks}
