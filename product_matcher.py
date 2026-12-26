"""Deterministic outdoor product matching. No model may set product prices.

All catalog entries are fictional portfolio/demo data.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CATALOG_PATH = Path(__file__).parent / "catalog" / "products.json"
ACTIVITIES = {"hiking", "camping", "trail", "casual"}
CATEGORIES = {
    "sepatu", "jaket", "atasan", "bawahan", "tas", "hidrasi", "lampu",
    "tenda", "tidur", "alas", "alat", "pelindung", "midlayer",
}


def load_catalog(path: str | Path = CATALOG_PATH) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        products = json.load(handle)
    if not isinstance(products, list):
        raise ValueError("Katalog harus berupa array JSON.")
    seen = set()
    for p in products:
        if not isinstance(p, dict) or not {"sku", "name", "category", "price", "activities", "features", "note"} <= p.keys():
            raise ValueError("Produk katalog tidak lengkap.")
        if not isinstance(p["sku"], str) or not p["sku"] or p["sku"] in seen:
            raise ValueError("SKU katalog kosong atau duplikat.")
        if p["category"] not in CATEGORIES or not set(p["activities"]) <= ACTIVITIES:
            raise ValueError("Kategori atau aktivitas tidak dikenal.")
        if isinstance(p["price"], bool) or not isinstance(p["price"], int) or p["price"] <= 0:
            raise ValueError("Harga harus bilangan bulat positif.")
        seen.add(p["sku"])
    return products


def rupiah(value: int) -> str:
    return f"Rp{int(value):,}".replace(",", ".")


def parse_budget(text: str) -> int | None:
    """Extract explicit Indonesian currency amounts; not arbitrary numbers/ages."""
    low = text.lower()
    # e.g. 1,5 juta or 2.5jt or 700 ribu
    matched = re.search(r"\b(?:rp\s*)?(\d+(?:[.,]\d+)?)\s*(juta|jt|ribu|rb)\b", low)
    if matched:
        number = float(matched.group(1).replace(",", "."))
        multiplier = 1_000_000 if matched.group(2) in ("juta", "jt") else 1_000
        return int(number * multiplier)
    # e.g. Rp1.500.000, Rp 800000; only explicit Rp prefix
    matched = re.search(r"\brp\s*(\d[\d.,]*)", low)
    if matched:
        digits = re.sub(r"[^0-9]", "", matched.group(1))
        return int(digits) if digits else None
    return None


def infer_preferences(text: str, activity: str = "hiking", weather: str = "normal") -> dict:
    s = text.lower()
    if re.search(r"\bcamping\b|\bkemah\b|\bberkemah\b|\bngecamp\b", s):
        activity = "camping"
    elif re.search(r"\btrail ?run\b|\blari trail\b", s):
        activity = "trail"
    elif re.search(r"\bhiking\b|\bmendaki\b|\bpendakian\b|\bgunung\b|\btrekking\b", s):
        activity = "hiking"
    elif re.search(r"\bjalan santai\b|\bpiknik\b|\bwisata kota\b", s):
        activity = "casual"
    if "hujan" in s:
        weather = "hujan"
    elif "dingin" in s:
        weather = "dingin"
    owned = set()
    # Recognize only a clause that states ownership, not 'butuh sepatu'.
    for m in re.finditer(r"(?:sudah\s+punya|udah\s+punya|saya\s+punya)\s+([^.!?;\n]+)", s):
        fragment = re.split(r"\b(?:tapi|namun|sedangkan|budget|dengan|dan ingin|dan butuh)\b", m.group(1))[0]
        category_terms = {
            "sepatu": ["sepatu"], "tas": ["tas", "daypack", "ransel", "carrier"],
            "jaket": ["jaket", "raincoat"], "tenda": ["tenda"],
            "atasan": ["kaos", "baju"], "bawahan": ["celana"],
            "hidrasi": ["botol"], "lampu": ["headlamp", "senter"],
            "tidur": ["sleeping bag"], "alas": ["matras"],
        }
        for cat, terms in category_terms.items():
            if any(re.search(r"\b" + re.escape(term) + r"\b", fragment) for term in terms):
                owned.add(cat)
    return {"activity": activity, "weather": weather, "owned": owned, "budget": parse_budget(text)}


def priority_categories(activity: str, weather: str) -> list[str]:
    priorities = {
        "hiking": ["sepatu", "tas", "hidrasi", "atasan", "bawahan", "jaket", "pelindung", "lampu", "alat", "midlayer"],
        "camping": ["tenda", "tidur", "alas", "lampu", "tas", "hidrasi", "sepatu", "jaket", "atasan", "bawahan", "midlayer"],
        "trail": ["sepatu", "hidrasi", "atasan", "bawahan", "tas", "jaket", "pelindung", "alat"],
        "casual": ["sepatu", "tas", "atasan", "jaket", "hidrasi", "midlayer"],
    }
    order = priorities[activity].copy()
    if weather == "hujan":
        order = ["jaket", "pelindung"] + [c for c in order if c not in {"jaket", "pelindung"}]
    if weather == "dingin":
        order = ["midlayer", "jaket"] + [c for c in order if c not in {"midlayer", "jaket"}]
    return order


def recommend(products: list[dict], *, activity: str, budget: int, weather: str = "normal", owned: set[str] | None = None) -> dict:
    """Return distinct categories within budget, cheapest compatible candidate per category.

    Portfolio heuristic, *not* a safety certification, availability check or optimum.
    """
    if activity not in ACTIVITIES:
        raise ValueError("Aktivitas tidak dikenal.")
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 0:
        raise ValueError("Budget harus bilangan bulat >= 0.")
    if weather not in {"normal", "hujan", "dingin"}:
        raise ValueError("Cuaca tidak dikenal.")
    owned = set(owned or set())
    choices, omitted, remaining = [], [], budget
    for category in priority_categories(activity, weather):
        if category in owned:
            continue
        compatible = sorted(
            (p for p in products if p["category"] == category and activity in p["activities"]),
            key=lambda p: (p["price"], p["sku"]),
        )
        if not compatible:
            continue
        product = compatible[0]
        if product["price"] <= remaining:
            choices.append(product)
            remaining -= product["price"]
        else:
            omitted.append(category)
    total = sum(p["price"] for p in choices)
    return {
        "activity": activity, "weather": weather, "budget": budget,
        "owned": sorted(owned), "products": choices, "total": total,
        "remaining": budget - total, "uncovered_categories": omitted,
        "catalog_mode": "DEMO_FICTIONAL",
    }


def format_recommendation(data: dict) -> str:
    if not data["products"]:
        return "Belum ada produk demo yang cocok dengan sisa budget. Pertimbangkan memakai perlengkapan yang sudah ada, menyewa, atau menyesuaikan rencana perjalanan."
    lines = ["**Rekomendasi berdasarkan katalog demo:**"]
    for p in data["products"]:
        lines.append(f"- **{p['name']}** (`{p['sku']}`) — {rupiah(p['price'])} ({p['category']})")
    lines += [f"\n**Total:** {rupiah(data['total'])} dari {rupiah(data['budget'])}.", f"**Sisa:** {rupiah(data['remaining'])}."]
    if data["uncovered_categories"]:
        lines.append("**Belum tercakup dalam budget:** " + ", ".join(data["uncovered_categories"]) + ". Ini belum merupakan perlengkapan lengkap untuk semua kondisi.")
    lines.append("\n_Harga dan produk fiktif, bukan stok/harga toko sungguhan. Pastikan rute, cuaca resmi, ukuran, dan perlengkapan keselamatan sebelum berangkat._")
    return "\n".join(lines)
