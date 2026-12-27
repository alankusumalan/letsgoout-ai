"""Deterministic product matching for a fictional outdoor store.

The LLM never chooses products or changes prices. This is a heuristic
portfolio demo, not a safety assessment or a trained recommendation model.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CATALOG_PATH = Path(__file__).parent / "catalog" / "products.json"
ACTIVITIES = {"hiking", "camping", "trail_running", "city_walk"}
WEATHER = {"normal", "rain", "cold"}
CATEGORIES = {
    "footwear", "outerwear", "top", "bottoms", "backpack", "hydration",
    "lighting", "tent", "sleeping_bag", "sleeping_mat", "trekking_poles",
    "rain_protection", "midlayer",
}
CATEGORY_LABELS = {
    "footwear": "Footwear", "outerwear": "Outerwear", "top": "Base layer / top",
    "bottoms": "Pants / bottoms", "backpack": "Backpacks", "hydration": "Hydration",
    "lighting": "Lighting", "tent": "Tents", "sleeping_bag": "Sleeping bags",
    "sleeping_mat": "Sleeping mats", "trekking_poles": "Trekking poles",
    "rain_protection": "Rain protection", "midlayer": "Warm midlayers",
}
CATEGORY_ICONS = {
    "footwear": "🥾", "outerwear": "🧥", "top": "👕", "bottoms": "👖",
    "backpack": "🎒", "hydration": "💧", "lighting": "🔦", "tent": "⛺",
    "sleeping_bag": "🛏️", "sleeping_mat": "🧺", "trekking_poles": "🥢",
    "rain_protection": "☔", "midlayer": "🧣",
}

PRIORITIES = {
    "hiking": ["footwear", "backpack", "hydration", "top", "bottoms", "outerwear", "lighting", "trekking_poles"],
    "camping": ["tent", "sleeping_bag", "sleeping_mat", "lighting", "backpack", "hydration", "footwear", "outerwear", "top", "bottoms"],
    "trail_running": ["footwear", "hydration", "top", "bottoms", "backpack", "outerwear"],
    "city_walk": ["footwear", "backpack", "top", "outerwear", "hydration"],
}


def load_catalog(path: str | Path = CATALOG_PATH) -> list[dict]:
    """Load validated fictional products. No external sources are consulted."""
    with open(path, encoding="utf-8") as f:
        products = json.load(f)
    if not isinstance(products, list) or not products:
        raise ValueError("The catalog must be a nonempty JSON array.")
    required = {"sku", "name", "category", "price", "activities", "features", "note", "tags"}
    skus = set()
    for p in products:
        if not isinstance(p, dict) or not required <= set(p):
            raise ValueError("Catalog entries must contain all required fields.")
        if not isinstance(p["sku"], str) or not p["sku"].strip() or p["sku"] in skus:
            raise ValueError("Catalog SKUs must be unique, nonempty strings.")
        if not isinstance(p["name"], str) or not p["name"].strip():
            raise ValueError("Product names cannot be empty.")
        if p["category"] not in CATEGORIES:
            raise ValueError("Unknown product category.")
        if type(p["price"]) is not int or p["price"] <= 0:
            raise ValueError("Product prices must be positive whole IDR amounts.")
        if not isinstance(p["activities"], list) or not p["activities"] or any(a not in ACTIVITIES for a in p["activities"]):
            raise ValueError("Each product needs recognized activities.")
        if not isinstance(p["features"], list) or not all(isinstance(f, str) for f in p["features"]):
            raise ValueError("Features must be a list of strings.")
        if not isinstance(p["note"], str) or not isinstance(p["tags"], list) or not all(isinstance(t, str) for t in p["tags"]):
            raise ValueError("Invalid notes/tags.")
        if p["category"] == "backpack" and (
            type(p.get("capacity_liters")) is not int or p["capacity_liters"] <= 0
        ):
            raise ValueError("Backpacks must declare a positive nominal volume in liters.")
        skus.add(p["sku"])
    return products


def format_idr(value: int) -> str:
    return f"IDR {int(value):,}"


def parse_budget(text: str) -> int | None:
    """Read an explicit budget amount in IDR, never infer prices from an age/date."""
    s = text.lower()
    scaled = re.search(r"\b(?:rp|idr)?\s*(\d+(?:[.,]\d+)?)\s*(million|mil|juta|jt|m|thousand|ribu|rb|k)\b", s)
    if scaled:
        amount = float(scaled.group(1).replace(",", "."))
        multiplier = 1_000_000 if scaled.group(2) in {"million", "mil", "juta", "jt", "m"} else 1_000
        return int(amount * multiplier)
    currency = re.search(r"\b(?:idr|rp)\s*([\d.,]+)\b", s)
    if currency:
        digits = re.sub(r"\D", "", currency.group(1))
        return int(digits) if digits else None
    budget = re.search(r"\bbudget\s*(?:is|of|around|about|:|=)?\s*(\d[\d,.]{3,})\b", s)
    if budget:
        digits = re.sub(r"\D", "", budget.group(1))
        return int(digits) if digits else None
    return None


OWNED_TERMS = {
    "footwear": ["shoes", "boots", "footwear", "sepatu"],
    "backpack": ["bag", "backpack", "daypack", "carrier", "rucksack", "tas"],
    "outerwear": ["jacket", "raincoat", "rain jacket", "jaket"],
    "top": ["shirt", "t-shirt", "tee", "kaos"],
    "bottoms": ["pants", "trousers", "celana"],
    "hydration": ["bottle", "water bottle", "botol"],
    "lighting": ["headlamp", "flashlight", "torch", "senter"],
    "tent": ["tent", "tenda"],
    "sleeping_bag": ["sleeping bag"],
    "sleeping_mat": ["sleeping mat", "mat", "matras"],
    "midlayer": ["fleece", "midlayer"],
    "rain_protection": ["poncho"],
}


def infer_preferences(text: str, activity: str = "hiking", weather: str = "normal") -> dict:
    """Lightweight English/Indonesian intent parser; explicit UI inputs stay authoritative otherwise."""
    s = text.lower()
    if re.search(r"\b(camping|camp|kemah|berkemah|ngecamp)\b", s):
        activity = "camping"
    elif re.search(r"\b(trail running|trail run|lari trail)\b", s):
        activity = "trail_running"
    elif re.search(r"\b(hiking|hike|day hike|trekking|mendaki|gunung)\b", s):
        activity = "hiking"
    elif re.search(r"\b(city walk|walking around town|city stroll|jalan santai|sightseeing)\b", s):
        activity = "city_walk"
    if re.search(r"\b(rain|rainy|raining|wet weather|hujan)\b", s):
        weather = "rain"
    elif re.search(r"\b(cold|chilly|freezing|dingin)\b", s):
        weather = "cold"
    owned: set[str] = set()
    ownership_phrases = r"(?:i\s+(?:already\s+)?(?:have|own)|i['’]ve\s+got|already\s+own|already\s+have|sudah\s+punya|udah\s+punya|saya\s+punya)\s+([^.!?;\n]+)"
    for m in re.finditer(ownership_phrases, s):
        fragment = re.split(r"\b(?:but|however|although|need|want|looking for|budget|tapi|namun)\b", m.group(1))[0]
        if re.search(r"\b(?:no|zero|not|none)\b", fragment):
            continue
        for category, terms in OWNED_TERMS.items():
            if any(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", fragment) for term in terms):
                owned.add(category)
    return {"activity": activity, "weather": weather, "budget": parse_budget(text), "owned": owned}


def priority_categories(activity: str, weather: str) -> list[str]:
    if activity not in ACTIVITIES or weather not in WEATHER:
        raise ValueError("Unknown activity or weather.")
    priority = PRIORITIES[activity].copy()
    if weather == "rain":
        extra = ["outerwear", "rain_protection"]
        priority = extra + [c for c in priority if c not in extra]
    if weather == "cold":
        extra = ["midlayer", "outerwear"]
        priority = extra + [c for c in priority if c not in extra]
    return priority


def compatible_products(products: list[dict], category: str, activity: str, weather: str) -> list[dict]:
    result = [p for p in products if p["category"] == category and activity in p["activities"]]
    # A 12 L casual pack should not silently replace a day-hike backpack.
    # This is a portfolio rule of thumb, not a universal packing standard.
    if activity == "hiking" and category == "backpack":
        result = [p for p in result if p.get("capacity_liters", 0) >= 18]
    # A windbreaker is *not* suitable as a substitute for a rain shell.
    if weather == "rain" and category == "outerwear":
        result = [p for p in result if "light_rain" in p["tags"]]
    if weather == "cold" and category == "midlayer":
        result = [p for p in result if "insulation" in p["tags"]]
    return sorted(result, key=lambda p: (p["price"], p["sku"]))


def _budget_check(budget: int, activity: str, weather: str, owned: set[str]) -> None:
    if type(budget) is not int or budget < 0:
        raise ValueError("Budget must be a nonnegative integer amount in IDR.")
    if activity not in ACTIVITIES or weather not in WEATHER:
        raise ValueError("Unknown activity or weather.")
    if not owned <= CATEGORIES:
        raise ValueError("Unknown owned-item category.")


def recommend(products: list[dict], *, activity: str, budget: int, weather: str = "normal", owned: set[str] | None = None) -> dict:
    """Greedy lowest-priced compatible product per category; not globally optimal."""
    owned = set(owned or set())
    _budget_check(budget, activity, weather, owned)
    selected, uncovered, unavailable, remaining = [], [], [], budget
    for category in priority_categories(activity, weather):
        if category in owned:
            continue
        options = compatible_products(products, category, activity, weather)
        if not options:
            unavailable.append(category)
            continue
        choice = options[0]
        if choice["price"] <= remaining:
            selected.append(choice)
            remaining -= choice["price"]
        else:
            uncovered.append(category)
    total = sum(p["price"] for p in selected)
    return {
        "activity": activity, "weather": weather, "budget": budget, "owned": sorted(owned),
        "products": selected, "total": total, "remaining": budget - total,
        "uncovered_categories": uncovered, "unavailable_categories": unavailable,
        "catalog_mode": "FICTIONAL_DEMO", "algorithm": "greedy_lowest_price_per_category",
    }


def build_outfit(products: list[dict], *, activity: str, weather: str, budget: int, owned: set[str] | None = None, layered: bool = False) -> dict:
    """Create a clothing-only outfit, identifying missing pieces instead of claiming completeness."""
    owned = set(owned or set())
    _budget_check(budget, activity, weather, owned)
    categories = ["footwear", "top", "bottoms"]
    if weather in {"rain", "cold"} or layered:
        categories.append("outerwear")
    if weather == "cold" or layered:
        categories.append("midlayer")
    selected, missing, unavailable, available = [], [], [], budget
    for category in categories:
        if category in owned:
            continue
        options = compatible_products(products, category, activity, weather)
        if not options:
            unavailable.append(category)
            continue
        product = options[0]
        if product["price"] <= available:
            selected.append(product)
            available -= product["price"]
        else:
            missing.append(category)
    total = sum(p["price"] for p in selected)
    return {
        "activity": activity, "weather": weather, "budget": budget,
        "owned": sorted(owned), "products": selected,
        "requested_categories": categories, "missing_budget": missing,
        "missing_catalog": unavailable, "total": total, "remaining": budget - total,
        "all_categories_covered": not missing and not unavailable,
        "catalog_mode": "FICTIONAL_DEMO",
    }


def cart_total(cart: dict[str, int], products: list[dict]) -> int:
    catalog = {p["sku"]: p for p in products}
    total = 0
    for sku, quantity in cart.items():
        if sku not in catalog or type(quantity) is not int or not 1 <= quantity <= 20:
            raise ValueError("Cart contains an invalid SKU or quantity.")
        total += catalog[sku]["price"] * quantity
    return total


def format_recommendation(data: dict) -> str:
    if not data["products"]:
        lead = "No demo products fit your remaining budget and preferences. Consider renting or adjusting your plan."
    else:
        lines = ["**Catalog-backed recommendations:**"]
        for p in data["products"]:
            lines.append(f"- **{p['name']}** (`{p['sku']}`) — {format_idr(p['price'])} · {CATEGORY_LABELS[p['category']]}")
        lead = "\n".join(lines)
    lines = [lead, f"\n**Basket total:** {format_idr(data['total'])} / {format_idr(data['budget'])}", f"**Remaining:** {format_idr(data['remaining'])}"]
    if data["owned"]:
        lines.append("**Already owned (not added):** " + ", ".join(CATEGORY_LABELS[x] for x in data["owned"]) + ".")
    if data["uncovered_categories"]:
        lines.append("**Outside this budget:** " + ", ".join(CATEGORY_LABELS[x] for x in data["uncovered_categories"]) + ".")
    if data["unavailable_categories"]:
        lines.append("**Not available in this demo catalog:** " + ", ".join(CATEGORY_LABELS[x] for x in data["unavailable_categories"]) + ".")
    lines.append("\n*Fictional products/prices. This is not a complete safety checklist. Verify weather, route, fit and certified specifications before traveling.*")
    return "\n".join(lines)
