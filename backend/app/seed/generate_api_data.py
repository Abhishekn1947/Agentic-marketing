#!/usr/bin/env python3
"""
Generate realistic dummy marketing API response data for:
  - Google Analytics 4
  - Google Ads
  - Meta Ads (Facebook/Instagram)
  - Klaviyo (Email Marketing)

All data mimics actual API response shapes with Printerpix-style eCommerce values.

Usage:
    python backend/app/seed/generate_api_data.py
"""

import json
import math
import os
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
random.seed(42)

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # ai-marketing-agents/
OUTPUT_ROOT = PROJECT_ROOT / "data" / "api_sources"

PRODUCTS = [
    {"name": "Custom Photo Book 8x8", "sku": "PB-8X8", "category": "Photo Books", "price": 29.99},
    {"name": "Custom Photo Book 11x14", "sku": "PB-11X14", "category": "Photo Books", "price": 49.99},
    {"name": "Personalized Fleece Blanket", "sku": "BL-FLEECE", "category": "Blankets", "price": 39.99},
    {"name": "Personalized Sherpa Blanket", "sku": "BL-SHERPA", "category": "Blankets", "price": 59.99},
    {"name": "Canvas Print 16x20", "sku": "CV-16X20", "category": "Canvas Prints", "price": 34.99},
    {"name": "Canvas Print 24x36", "sku": "CV-24X36", "category": "Canvas Prints", "price": 64.99},
    {"name": "Custom Photo Mug 11oz", "sku": "MG-11OZ", "category": "Mugs", "price": 14.99},
    {"name": "Custom Photo Mug 15oz", "sku": "MG-15OZ", "category": "Mugs", "price": 17.99},
    {"name": "Personalized Greeting Cards (25pk)", "sku": "CD-25PK", "category": "Cards", "price": 24.99},
    {"name": "Personalized Holiday Cards (50pk)", "sku": "CD-50PK", "category": "Cards", "price": 44.99},
    {"name": "Metal Print 12x18", "sku": "MT-12X18", "category": "Canvas Prints", "price": 44.99},
    {"name": "Photo Calendar 2026", "sku": "CAL-2026", "category": "Photo Books", "price": 19.99},
]

COUNTRIES_WEIGHTED = (
    [("United States", "US")] * 70
    + [("United Kingdom", "GB")] * 20
    + [("Canada", "CA")] * 3
    + [("Australia", "AU")] * 2
    + [("Germany", "DE")] * 2
    + [("France", "FR")] * 1
    + [("Netherlands", "NL")] * 1
    + [("Ireland", "IE")] * 1
)

US_CITIES = [
    "New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
    "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville",
    "Fort Worth", "Columbus", "Charlotte", "Indianapolis", "San Francisco",
    "Seattle", "Denver", "Nashville",
]
UK_CITIES = ["London", "Manchester", "Birmingham", "Leeds", "Glasgow", "Edinburgh", "Bristol", "Liverpool"]
OTHER_CITIES = ["Toronto", "Sydney", "Berlin", "Paris", "Amsterdam", "Dublin", "Melbourne", "Vancouver"]

SOURCES = [
    ("google", "cpc"), ("google", "organic"), ("facebook", "cpc"),
    ("instagram", "cpc"), ("bing", "cpc"), ("email", "newsletter"),
    ("direct", "(none)"), ("referral", "partner_site"),
]

DEVICES = ["desktop", "mobile", "tablet"]
DEVICE_WEIGHTS = [0.35, 0.55, 0.10]

AGE_BRACKETS = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
GENDERS = ["male", "female"]
INTERESTS = [
    "Photography", "Home Decor", "Gift Giving", "DIY & Crafts",
    "Family & Parenting", "Travel", "Pets", "Weddings",
    "Scrapbooking", "Interior Design", "Cooking", "Fitness",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def _write_json(path: Path, data, label: str) -> int:
    """Write data to JSON file. Return record count."""
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)
    count = len(data) if isinstance(data, list) else sum(len(v) if isinstance(v, list) else 1 for v in data.values()) if isinstance(data, dict) else 1
    return count


def _pick_country():
    c = random.choice(COUNTRIES_WEIGHTED)
    return c


def _pick_city(country_code):
    if country_code == "US":
        return random.choice(US_CITIES)
    elif country_code == "GB":
        return random.choice(UK_CITIES)
    return random.choice(OTHER_CITIES)


def _seasonal_multiplier(dt: datetime) -> float:
    """Return a multiplier based on seasonal eCommerce patterns."""
    m, d = dt.month, dt.day
    # Black Friday / Cyber Monday week (late Nov)
    if m == 11 and 22 <= d <= 30:
        return random.uniform(2.5, 4.0)
    # December holiday rush
    if m == 12 and d <= 23:
        return random.uniform(2.0, 3.5)
    # Valentine's window
    if m == 2 and 1 <= d <= 14:
        return random.uniform(1.5, 2.2)
    # Mother's Day window (early May)
    if m == 5 and 1 <= d <= 12:
        return random.uniform(1.4, 2.0)
    # Father's Day window (mid June)
    if m == 6 and 10 <= d <= 20:
        return random.uniform(1.3, 1.8)
    # January post-holiday dip
    if m == 1:
        return random.uniform(0.6, 0.8)
    # Summer lull
    if m in (7, 8):
        return random.uniform(0.7, 0.9)
    return random.uniform(0.9, 1.1)


def _date_range(days=90, end_date=None):
    end = end_date or datetime(2026, 3, 31)
    return [end - timedelta(days=i) for i in range(days - 1, -1, -1)]


def _uuid():
    return str(uuid.uuid4())


def _round2(v):
    return round(v, 2)


# ---------------------------------------------------------------------------
# 1. Google Analytics 4
# ---------------------------------------------------------------------------
def generate_ga4_traffic_overview() -> list:
    """90 days x source/medium daily rows."""
    rows = []
    for dt in _date_range(90):
        sm = _seasonal_multiplier(dt)
        for source, medium in SOURCES:
            base_sessions = {"google/cpc": 1200, "google/organic": 2500,
                             "facebook/cpc": 800, "instagram/cpc": 400,
                             "bing/cpc": 200, "email/newsletter": 600,
                             "direct/(none)": 1500, "referral/partner_site": 150}
            key = f"{source}/{medium}"
            base = base_sessions.get(key, 300)
            sessions = max(1, int(base * sm * random.uniform(0.8, 1.2)))
            users = max(1, int(sessions * random.uniform(0.75, 0.95)))
            pageviews = int(sessions * random.uniform(2.0, 4.5))
            bounce = _round2(random.uniform(0.30, 0.65) if medium != "cpc" else random.uniform(0.40, 0.70))
            avg_dur = _round2(random.uniform(60, 240))
            rows.append({
                "date": dt.strftime("%Y-%m-%d"),
                "source": source,
                "medium": medium,
                "sessions": sessions,
                "totalUsers": users,
                "screenPageViews": pageviews,
                "bounceRate": bounce,
                "averageSessionDuration": avg_dur,
            })
    return rows


def generate_ga4_conversion_events(n=15000) -> list:
    events = []
    event_names = ["purchase", "add_to_cart", "begin_checkout", "view_item", "sign_up",
                   "add_payment_info", "generate_lead"]
    event_weights = [0.08, 0.20, 0.12, 0.40, 0.05, 0.10, 0.05]
    for _ in range(n):
        dt = random.choice(_date_range(90))
        sm = _seasonal_multiplier(dt)
        ev = random.choices(event_names, weights=event_weights, k=1)[0]
        src, med = random.choice(SOURCES)
        country_name, country_code = _pick_country()
        dev = random.choices(DEVICES, weights=DEVICE_WEIGHTS, k=1)[0]
        value = 0.0
        if ev == "purchase":
            value = _round2(random.uniform(15, 150) * sm)
        elif ev in ("add_to_cart", "begin_checkout"):
            value = _round2(random.uniform(10, 120) * sm)
        campaign = random.choice([
            "spring_sale", "summer_promo", "holiday_rush", "retargeting_jan",
            "valentines_special", "mothers_day", "fathers_day", "bfcm_2025",
            "evergreen_brand", "new_year_clearance", None
        ])
        events.append({
            "event_timestamp": (dt + timedelta(seconds=random.randint(0, 86399))).isoformat() + "Z",
            "event_name": ev,
            "source": src,
            "medium": med,
            "campaign": campaign,
            "device_category": dev,
            "country": country_code,
            "city": _pick_city(country_code),
            "value": value,
            "currency": "USD" if country_code == "US" else ("GBP" if country_code == "GB" else "USD"),
        })
    return events


def generate_ga4_ecommerce_purchases(n=7000) -> list:
    purchases = []
    coupon_codes = [None, None, None, "WELCOME10", "SAVE20", "HOLIDAY15", "VIP25", "FREESHIP"]
    for _ in range(n):
        dt = random.choice(_date_range(90))
        sm = _seasonal_multiplier(dt)
        num_items = random.choices([1, 2, 3, 4, 5], weights=[0.40, 0.30, 0.15, 0.10, 0.05], k=1)[0]
        items = []
        revenue = 0.0
        for _ in range(num_items):
            prod = random.choice(PRODUCTS)
            qty = random.choices([1, 2, 3], weights=[0.7, 0.2, 0.1], k=1)[0]
            item_price = _round2(prod["price"] * random.uniform(0.8, 1.0) * sm)
            item_rev = _round2(item_price * qty)
            revenue += item_rev
            items.append({
                "item_id": prod["sku"],
                "item_name": prod["name"],
                "item_category": prod["category"],
                "quantity": qty,
                "price": item_price,
                "item_revenue": item_rev,
            })
        tax = _round2(revenue * random.uniform(0.05, 0.10))
        shipping = _round2(random.choice([0.0, 5.99, 7.99, 9.99]) if revenue < 50 else random.choice([0.0, 0.0, 5.99]))
        coupon = random.choice(coupon_codes)
        discount = _round2(revenue * random.uniform(0.10, 0.25)) if coupon else 0.0
        country_name, country_code = _pick_country()
        purchases.append({
            "transaction_id": f"TXN-{_uuid()[:8].upper()}",
            "event_timestamp": (dt + timedelta(seconds=random.randint(0, 86399))).isoformat() + "Z",
            "items": items,
            "revenue": _round2(revenue),
            "tax": tax,
            "shipping": shipping,
            "discount": discount,
            "coupon": coupon,
            "total": _round2(revenue + tax + shipping - discount),
            "currency": "USD" if country_code == "US" else ("GBP" if country_code == "GB" else "USD"),
            "country": country_code,
            "city": _pick_city(country_code),
            "device_category": random.choices(DEVICES, weights=DEVICE_WEIGHTS, k=1)[0],
            "source": random.choice(SOURCES)[0],
        })
    return purchases


def generate_ga4_audience_overview(n=20000) -> list:
    """User demographics."""
    users = []
    for _ in range(n):
        country_name, country_code = _pick_country()
        age = random.choices(AGE_BRACKETS, weights=[0.10, 0.30, 0.25, 0.18, 0.12, 0.05], k=1)[0]
        gender = random.choices(GENDERS, weights=[0.42, 0.58], k=1)[0]
        num_interests = random.randint(1, 4)
        user_interests = random.sample(INTERESTS, num_interests)
        users.append({
            "user_id": _uuid(),
            "age_bracket": age,
            "gender": gender,
            "interests": user_interests,
            "city": _pick_city(country_code),
            "country": country_code,
            "device_category": random.choices(DEVICES, weights=DEVICE_WEIGHTS, k=1)[0],
            "sessions": random.randint(1, 25),
            "totalPurchaseRevenue": _round2(random.uniform(0, 300)) if random.random() < 0.12 else 0.0,
            "firstSessionDate": (datetime(2026, 3, 31) - timedelta(days=random.randint(0, 365))).strftime("%Y-%m-%d"),
        })
    return users


# ---------------------------------------------------------------------------
# 2. Google Ads
# ---------------------------------------------------------------------------
GOOGLE_CAMPAIGNS = [
    {"id": "GA-10001", "name": "Brand - Printerpix", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10002", "name": "Brand - Photo Gifts", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10003", "name": "NB - Photo Books", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10004", "name": "NB - Canvas Prints", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10005", "name": "NB - Custom Blankets", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10006", "name": "NB - Photo Mugs", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10007", "name": "NB - Greeting Cards", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10008", "name": "Shopping - Photo Books", "type": "SHOPPING", "status": "ENABLED"},
    {"id": "GA-10009", "name": "Shopping - Canvas & Prints", "type": "SHOPPING", "status": "ENABLED"},
    {"id": "GA-10010", "name": "Shopping - Blankets", "type": "SHOPPING", "status": "ENABLED"},
    {"id": "GA-10011", "name": "Shopping - Mugs & Gifts", "type": "SHOPPING", "status": "ENABLED"},
    {"id": "GA-10012", "name": "Display - Retargeting", "type": "DISPLAY", "status": "ENABLED"},
    {"id": "GA-10013", "name": "Display - Prospecting", "type": "DISPLAY", "status": "ENABLED"},
    {"id": "GA-10014", "name": "PMax - All Products", "type": "PERFORMANCE_MAX", "status": "ENABLED"},
    {"id": "GA-10015", "name": "PMax - Seasonal", "type": "PERFORMANCE_MAX", "status": "ENABLED"},
    {"id": "GA-10016", "name": "Video - Brand Awareness", "type": "VIDEO", "status": "ENABLED"},
    {"id": "GA-10017", "name": "Video - Product Demo", "type": "VIDEO", "status": "PAUSED"},
    {"id": "GA-10018", "name": "NB - Personalized Gifts", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10019", "name": "DSA - All Pages", "type": "SEARCH", "status": "ENABLED"},
    {"id": "GA-10020", "name": "Shopping - Holiday Special", "type": "SHOPPING", "status": "PAUSED"},
]


def _campaign_metrics(campaign_type, seasonal_mult):
    """Return realistic daily metrics based on campaign type."""
    if campaign_type == "SEARCH":
        impressions = int(random.uniform(800, 3000) * seasonal_mult)
        ctr = random.uniform(0.02, 0.05)
        clicks = max(1, int(impressions * ctr))
        avg_cpc = _round2(random.uniform(0.60, 2.50))
        cost = _round2(clicks * avg_cpc)
        conv_rate = random.uniform(0.03, 0.08)
        conversions = max(0, int(clicks * conv_rate))
        roas = random.uniform(3.0, 6.0)
    elif campaign_type == "SHOPPING":
        impressions = int(random.uniform(2000, 8000) * seasonal_mult)
        ctr = random.uniform(0.01, 0.03)
        clicks = max(1, int(impressions * ctr))
        avg_cpc = _round2(random.uniform(0.30, 1.20))
        cost = _round2(clicks * avg_cpc)
        conv_rate = random.uniform(0.02, 0.06)
        conversions = max(0, int(clicks * conv_rate))
        roas = random.uniform(3.0, 5.0)
    elif campaign_type == "DISPLAY":
        impressions = int(random.uniform(10000, 50000) * seasonal_mult)
        ctr = random.uniform(0.003, 0.008)
        clicks = max(1, int(impressions * ctr))
        avg_cpc = _round2(random.uniform(0.20, 0.80))
        cost = _round2(clicks * avg_cpc)
        conv_rate = random.uniform(0.005, 0.02)
        conversions = max(0, int(clicks * conv_rate))
        roas = random.uniform(1.5, 10.0) if "Retargeting" in "" else random.uniform(1.5, 3.0)
    elif campaign_type == "PERFORMANCE_MAX":
        impressions = int(random.uniform(5000, 20000) * seasonal_mult)
        ctr = random.uniform(0.01, 0.025)
        clicks = max(1, int(impressions * ctr))
        avg_cpc = _round2(random.uniform(0.40, 1.50))
        cost = _round2(clicks * avg_cpc)
        conv_rate = random.uniform(0.025, 0.06)
        conversions = max(0, int(clicks * conv_rate))
        roas = random.uniform(2.5, 5.5)
    else:  # VIDEO
        impressions = int(random.uniform(15000, 60000) * seasonal_mult)
        ctr = random.uniform(0.005, 0.015)
        clicks = max(1, int(impressions * ctr))
        avg_cpc = _round2(random.uniform(0.05, 0.25))
        cost = _round2(clicks * avg_cpc)
        conv_rate = random.uniform(0.001, 0.005)
        conversions = max(0, int(clicks * conv_rate))
        roas = random.uniform(0.5, 2.0)

    conv_value = _round2(cost * roas) if conversions > 0 else 0.0
    cost_per_conv = _round2(cost / conversions) if conversions > 0 else 0.0
    actual_ctr = _round2(clicks / impressions, ) if impressions > 0 else 0.0
    actual_roas = _round2(conv_value / cost) if cost > 0 else 0.0

    return {
        "impressions": impressions,
        "clicks": clicks,
        "cost": cost,
        "conversions": conversions,
        "conversion_value": conv_value,
        "ctr": _round2(actual_ctr * 100),
        "avg_cpc": avg_cpc,
        "cost_per_conversion": cost_per_conv,
        "roas": actual_roas,
    }


def generate_google_ads_campaigns() -> list:
    rows = []
    for dt in _date_range(90):
        sm = _seasonal_multiplier(dt)
        for camp in GOOGLE_CAMPAIGNS:
            if camp["status"] == "PAUSED" and random.random() < 0.7:
                continue
            m = _campaign_metrics(camp["type"], sm)
            # Fix retargeting ROAS
            if "Retargeting" in camp["name"]:
                roas_mult = random.uniform(5.0, 10.0) / max(m["roas"], 0.01)
                m["conversion_value"] = _round2(m["cost"] * random.uniform(5.0, 10.0))
                m["roas"] = _round2(m["conversion_value"] / m["cost"]) if m["cost"] > 0 else 0.0
            row = {
                "date": dt.strftime("%Y-%m-%d"),
                "campaign_id": camp["id"],
                "campaign_name": camp["name"],
                "campaign_type": camp["type"],
                "status": camp["status"],
            }
            row.update(m)
            rows.append(row)
    return rows


def generate_google_ads_ad_groups() -> list:
    """60 ad groups across campaigns."""
    ad_groups = []
    keyword_themes = {
        "Photo Books": ["custom photo book", "personalized photo album", "photo book printing", "create photo book online", "best photo book maker"],
        "Canvas Prints": ["canvas print custom", "photo canvas", "custom wall art", "canvas photo print", "large canvas prints"],
        "Blankets": ["personalized blanket", "custom photo blanket", "fleece blanket with photo", "sherpa blanket custom", "gift blanket"],
        "Mugs": ["custom photo mug", "personalized mug", "create your own mug", "photo mug gift", "custom coffee mug"],
        "Cards": ["personalized greeting cards", "custom holiday cards", "photo cards online", "personalized birthday cards", "custom thank you cards"],
        "General Gifts": ["personalized gifts", "custom photo gifts", "unique gift ideas", "photo gift ideas", "custom gifts online"],
    }
    ag_id = 20001
    for camp in GOOGLE_CAMPAIGNS:
        if camp["type"] in ("SEARCH", "SHOPPING"):
            num_groups = random.randint(3, 6)
            theme_keys = list(keyword_themes.keys())
            for i in range(num_groups):
                theme = random.choice(theme_keys)
                kws = keyword_themes[theme]
                keywords = []
                for kw in random.sample(kws, min(len(kws), random.randint(2, 5))):
                    keywords.append({
                        "keyword": kw,
                        "match_type": random.choice(["EXACT", "PHRASE", "BROAD"]),
                        "max_cpc_bid": _round2(random.uniform(0.50, 3.00)),
                        "quality_score": random.randint(5, 10),
                    })
                ad_groups.append({
                    "ad_group_id": f"AG-{ag_id}",
                    "campaign_id": camp["id"],
                    "campaign_name": camp["name"],
                    "ad_group_name": f"{camp['name']} - {theme} {i+1}",
                    "status": camp["status"],
                    "default_cpc_bid": _round2(random.uniform(0.80, 2.50)),
                    "keywords": keywords,
                })
                ag_id += 1
                if len(ad_groups) >= 60:
                    break
        if len(ad_groups) >= 60:
            break
    return ad_groups[:60]


def generate_google_ads_keywords(n=200) -> list:
    all_kws = [
        "custom photo book", "personalized photo album", "photo book online", "make photo book",
        "canvas prints custom", "photo on canvas", "large canvas print", "wall art custom",
        "personalized blanket", "photo blanket", "fleece blanket custom", "sherpa blanket photo",
        "custom mug", "photo mug", "personalized coffee mug", "create custom mug",
        "personalized cards", "custom greeting cards", "holiday cards custom", "photo cards",
        "personalized gifts", "custom photo gifts", "unique gifts", "photo gift ideas",
        "printerpix", "printerpix review", "printerpix coupon",
        "photo book valentines", "mothers day gift photo", "fathers day personalized",
        "christmas photo gifts", "black friday photo deals",
        "wedding photo book", "baby photo book", "travel photo album",
        "pet photo blanket", "family photo canvas", "graduation photo gifts",
        "best photo printing", "cheap canvas prints", "affordable photo books",
        "photo printing service", "online photo gifts", "photo book deals",
    ]
    # Pad to n
    while len(all_kws) < n:
        base = random.choice(all_kws[:30])
        suffix = random.choice(["cheap", "best", "online", "near me", "uk", "usa", "2026", "sale", "deals", "free shipping"])
        all_kws.append(f"{base} {suffix}")
    all_kws = all_kws[:n]

    rows = []
    for kw in all_kws:
        impressions = random.randint(100, 25000)
        ctr = random.uniform(0.02, 0.06)
        clicks = max(0, int(impressions * ctr))
        avg_cpc = _round2(random.uniform(0.40, 3.00))
        cost = _round2(clicks * avg_cpc)
        conv_rate = random.uniform(0.02, 0.08)
        conversions = max(0, int(clicks * conv_rate))
        rows.append({
            "keyword": kw,
            "match_type": random.choice(["EXACT", "PHRASE", "BROAD"]),
            "impressions": impressions,
            "clicks": clicks,
            "cost": cost,
            "conversions": conversions,
            "conversion_value": _round2(conversions * random.uniform(25, 80)),
            "quality_score": random.randint(3, 10),
            "avg_position": _round2(random.uniform(1.0, 4.5)),
            "ctr": _round2((clicks / impressions * 100) if impressions else 0),
            "avg_cpc": avg_cpc,
        })
    return rows


def generate_google_ads_search_terms(n=500) -> list:
    bases = [
        "photo book", "canvas print", "blanket", "mug", "cards", "gift",
        "personalized", "custom", "photo", "printing", "printerpix",
    ]
    modifiers = [
        "cheap", "best", "online", "near me", "uk", "for mom", "for dad",
        "christmas", "valentines", "birthday", "wedding", "baby", "pet",
        "coupon", "deal", "sale", "review", "how to make", "where to buy",
        "free shipping", "fast delivery", "quality", "luxury", "premium",
    ]
    terms_set = set()
    while len(terms_set) < n:
        b = random.choice(bases)
        m = random.choice(modifiers)
        terms_set.add(f"{b} {m}" if random.random() > 0.3 else f"{m} {b}")

    rows = []
    for term in list(terms_set)[:n]:
        impressions = random.randint(1, 5000)
        ctr = random.uniform(0.01, 0.06)
        clicks = max(0, int(impressions * ctr))
        cost = _round2(clicks * random.uniform(0.30, 2.50))
        rows.append({
            "search_term": term,
            "match_type": random.choice(["EXACT", "PHRASE", "BROAD", "CLOSE_VARIANT"]),
            "campaign_name": random.choice(GOOGLE_CAMPAIGNS)["name"],
            "impressions": impressions,
            "clicks": clicks,
            "cost": cost,
            "conversions": max(0, int(clicks * random.uniform(0.01, 0.06))),
            "ctr": _round2((clicks / impressions * 100) if impressions else 0),
        })
    return rows


# ---------------------------------------------------------------------------
# 3. Meta Ads
# ---------------------------------------------------------------------------
META_CAMPAIGNS = [
    {"id": "MC-50001", "name": "Prospecting - Photo Books", "objective": "CONVERSIONS", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 150.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50002", "name": "Prospecting - Canvas Prints", "objective": "CONVERSIONS", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 120.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50003", "name": "Prospecting - Blankets & Gifts", "objective": "CONVERSIONS", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 100.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50004", "name": "Retargeting - All Products", "objective": "CONVERSIONS", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 200.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50005", "name": "Retargeting - Abandoned Cart", "objective": "CONVERSIONS", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 80.0, "bid_strategy": "COST_CAP"},
    {"id": "MC-50006", "name": "DPA - All Products", "objective": "CATALOG_SALES", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 250.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50007", "name": "Lookalike - Purchasers", "objective": "CONVERSIONS", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 180.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50008", "name": "Lookalike - High Value", "objective": "CONVERSIONS", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 100.0, "bid_strategy": "COST_CAP"},
    {"id": "MC-50009", "name": "Brand Awareness - Video", "objective": "BRAND_AWARENESS", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 75.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50010", "name": "Engagement - UGC", "objective": "POST_ENGAGEMENT", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 50.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50011", "name": "Valentines - Special", "objective": "CONVERSIONS", "status": "PAUSED", "budget_type": "lifetime", "daily_budget": 2000.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50012", "name": "Mothers Day - Gifts", "objective": "CONVERSIONS", "status": "PAUSED", "budget_type": "lifetime", "daily_budget": 1500.0, "bid_strategy": "COST_CAP"},
    {"id": "MC-50013", "name": "BFCM - All Products", "objective": "CONVERSIONS", "status": "PAUSED", "budget_type": "lifetime", "daily_budget": 5000.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50014", "name": "Holiday - Gift Guide", "objective": "CONVERSIONS", "status": "PAUSED", "budget_type": "lifetime", "daily_budget": 3000.0, "bid_strategy": "LOWEST_COST"},
    {"id": "MC-50015", "name": "Lead Gen - Newsletter", "objective": "LEAD_GENERATION", "status": "ACTIVE", "budget_type": "daily", "daily_budget": 40.0, "bid_strategy": "LOWEST_COST"},
]


def generate_meta_campaigns() -> list:
    return META_CAMPAIGNS


def generate_meta_adsets() -> list:
    adsets = []
    interest_pools = [
        ["Photography", "Photo editing", "DSLR cameras"],
        ["Home decor", "Interior design", "Wall art"],
        ["Gift giving", "Holidays", "Special occasions"],
        ["Parenting", "Family", "Newborn photography"],
        ["Weddings", "Wedding planning", "Bridal"],
        ["Pet owners", "Dog lovers", "Cat lovers"],
        ["DIY crafts", "Scrapbooking", "Art supplies"],
    ]
    placements = ["facebook_feed", "instagram_feed", "instagram_stories",
                   "facebook_stories", "audience_network", "messenger",
                   "instagram_reels", "facebook_reels"]
    as_id = 60001
    for camp in META_CAMPAIGNS:
        num_adsets = random.randint(2, 4)
        for i in range(num_adsets):
            age_min = random.choice([18, 21, 25, 30, 35])
            age_max = random.choice([45, 50, 55, 60, 65])
            if age_max <= age_min:
                age_max = age_min + 15
            targeting = {
                "age_min": age_min,
                "age_max": age_max,
                "genders": random.choice([["all"], ["female"], ["male"], ["female"]]),
                "interests": random.choice(interest_pools),
                "geo_locations": {
                    "countries": random.choice([["US"], ["US", "GB"], ["US", "GB", "CA"]]),
                },
            }
            if "Lookalike" in camp["name"]:
                targeting["custom_audiences"] = [{
                    "id": f"LA-{random.randint(1000,9999)}",
                    "name": f"Lookalike - {'Purchasers' if 'Purchasers' in camp['name'] else 'High LTV'} {random.choice([1,2,3])}%",
                    "type": "lookalike",
                }]
            elif "Retargeting" in camp["name"]:
                targeting["custom_audiences"] = [{
                    "id": f"CA-{random.randint(1000,9999)}",
                    "name": random.choice(["Website Visitors 30d", "Add to Cart 14d", "Viewed Product 7d", "Past Purchasers 180d"]),
                    "type": "custom",
                }]
            selected_placements = random.sample(placements, random.randint(3, 6))
            adsets.append({
                "adset_id": f"AS-{as_id}",
                "campaign_id": camp["id"],
                "campaign_name": camp["name"],
                "adset_name": f"{camp['name']} - Set {i+1}",
                "status": camp["status"],
                "targeting": targeting,
                "placements": selected_placements,
                "daily_budget": _round2(camp["daily_budget"] / num_adsets),
                "optimization_goal": "OFFSITE_CONVERSIONS" if camp["objective"] == "CONVERSIONS" else camp["objective"],
            })
            as_id += 1
            if len(adsets) >= 40:
                break
        if len(adsets) >= 40:
            break
    return adsets[:40]


def generate_meta_ads_performance() -> list:
    """80 ads x 60 days."""
    ad_formats = ["image", "video", "carousel", "collection"]
    ad_names_parts = [
        ["UGC", "Studio", "Lifestyle", "Product"],
        ["Photo Book", "Canvas", "Blanket", "Mug", "Gift"],
        ["v1", "v2", "v3", "v4"],
    ]
    ads = []
    for i in range(80):
        ads.append({
            "id": f"AD-{70001 + i}",
            "name": f"{random.choice(ad_names_parts[0])} - {random.choice(ad_names_parts[1])} - {random.choice(ad_names_parts[2])}",
            "format": random.choice(ad_formats),
            "campaign_id": random.choice(META_CAMPAIGNS)["id"],
        })

    rows = []
    for dt in _date_range(60):
        sm = _seasonal_multiplier(dt)
        for ad in ads:
            camp = next((c for c in META_CAMPAIGNS if c["id"] == ad["campaign_id"]), META_CAMPAIGNS[0])
            is_retargeting = "Retargeting" in camp["name"] or "DPA" in camp["name"]
            impressions = int(random.uniform(500, 5000) * sm)
            ctr = random.uniform(0.008, 0.02)
            if is_retargeting:
                ctr = random.uniform(0.015, 0.035)
            clicks = max(1, int(impressions * ctr))
            cpc = _round2(random.uniform(0.30, 1.80))
            spend = _round2(clicks * cpc)
            cpm = _round2((spend / impressions * 1000) if impressions else 0)
            frequency = _round2(random.uniform(1.0, 3.5))

            # Actions
            purchase_rate = random.uniform(0.01, 0.04) if is_retargeting else random.uniform(0.005, 0.02)
            purchases = max(0, int(clicks * purchase_rate))
            add_to_carts = max(purchases, int(clicks * random.uniform(0.03, 0.10)))
            view_content = max(add_to_carts, int(clicks * random.uniform(0.15, 0.40)))
            purchase_value = _round2(purchases * random.uniform(30, 80) * sm)
            roas = _round2(purchase_value / spend) if spend > 0 else 0.0

            rows.append({
                "date": dt.strftime("%Y-%m-%d"),
                "ad_id": ad["id"],
                "ad_name": ad["name"],
                "ad_format": ad["format"],
                "campaign_id": ad["campaign_id"],
                "impressions": impressions,
                "clicks": clicks,
                "spend": spend,
                "actions": {
                    "purchase": purchases,
                    "add_to_cart": add_to_carts,
                    "view_content": view_content,
                    "initiate_checkout": max(0, int(add_to_carts * random.uniform(0.3, 0.7))),
                    "add_payment_info": max(0, int(add_to_carts * random.uniform(0.2, 0.5))),
                },
                "purchase_value": purchase_value,
                "cpc": cpc,
                "cpm": cpm,
                "ctr": _round2(clicks / impressions * 100) if impressions else 0.0,
                "roas": roas,
                "frequency": frequency,
            })
    return rows


def generate_meta_audience_insights() -> list:
    audiences = []
    audience_defs = [
        ("Website Visitors - 30 Days", "custom", 180000),
        ("Website Visitors - 7 Days", "custom", 55000),
        ("Add to Cart - 14 Days", "custom", 28000),
        ("Purchasers - 180 Days", "custom", 42000),
        ("Purchasers - 30 Days", "custom", 12000),
        ("High Value Customers", "custom", 8500),
        ("Email Subscribers", "custom", 95000),
        ("Engaged Instagram", "custom", 62000),
        ("Video Viewers 75%", "custom", 35000),
        ("Page Engagers", "custom", 48000),
        ("Lookalike 1% - Purchasers US", "lookalike", 2100000),
        ("Lookalike 2% - Purchasers US", "lookalike", 4200000),
        ("Lookalike 1% - High LTV US", "lookalike", 2100000),
        ("Lookalike 3% - Purchasers US", "lookalike", 6300000),
        ("Lookalike 1% - Purchasers UK", "lookalike", 680000),
        ("Lookalike 1% - Add to Cart US", "lookalike", 2100000),
        ("Interest - Photography Enthusiasts", "saved", 15000000),
        ("Interest - Home Decor Shoppers", "saved", 22000000),
        ("Interest - Gift Givers", "saved", 18000000),
        ("Interest - DIY & Crafts", "saved", 12000000),
    ]
    for name, atype, size in audience_defs:
        reach_pct = random.uniform(0.30, 0.80)
        audiences.append({
            "audience_id": f"AUD-{random.randint(100000, 999999)}",
            "name": name,
            "type": atype,
            "size": size + random.randint(-int(size * 0.05), int(size * 0.05)),
            "estimated_daily_reach": int(size * reach_pct / 30),
            "overlap_with_purchasers": _round2(random.uniform(0.02, 0.35) if atype == "saved" else random.uniform(0.10, 0.80)),
            "top_countries": [{"country": "US", "pct": 0.70}, {"country": "GB", "pct": 0.20}, {"country": "CA", "pct": 0.05}],
            "gender_split": {"female": _round2(random.uniform(0.50, 0.65)), "male": _round2(random.uniform(0.35, 0.50))},
            "top_age_range": random.choice(["25-34", "25-44", "35-54", "30-49"]),
        })
    return audiences


# ---------------------------------------------------------------------------
# 4. Klaviyo
# ---------------------------------------------------------------------------
def generate_klaviyo_flows() -> list:
    flows = [
        {"id": "FL-001", "name": "Welcome Series", "trigger": "list_subscribe", "status": "live",
         "emails": 5, "sms": 1},
        {"id": "FL-002", "name": "Abandoned Cart", "trigger": "checkout_started", "status": "live",
         "emails": 3, "sms": 1},
        {"id": "FL-003", "name": "Post Purchase", "trigger": "order_placed", "status": "live",
         "emails": 4, "sms": 0},
        {"id": "FL-004", "name": "Win-Back", "trigger": "inactive_90_days", "status": "live",
         "emails": 3, "sms": 1},
        {"id": "FL-005", "name": "Browse Abandonment", "trigger": "viewed_product", "status": "live",
         "emails": 2, "sms": 0},
        {"id": "FL-006", "name": "Birthday", "trigger": "birthday_property", "status": "live",
         "emails": 1, "sms": 1},
        {"id": "FL-007", "name": "VIP Rewards", "trigger": "total_spent_over_200", "status": "live",
         "emails": 3, "sms": 0},
        {"id": "FL-008", "name": "Re-Engagement", "trigger": "inactive_180_days", "status": "live",
         "emails": 4, "sms": 1},
    ]
    for flow in flows:
        recipients = random.randint(5000, 80000)
        open_rate = random.uniform(0.25, 0.50)  # flows have higher open rates
        click_rate = random.uniform(0.03, 0.10)
        conv_rate = random.uniform(0.01, 0.08)
        if flow["name"] == "Abandoned Cart":
            conv_rate = random.uniform(0.05, 0.15)
            open_rate = random.uniform(0.35, 0.55)
        elif flow["name"] == "Welcome Series":
            open_rate = random.uniform(0.40, 0.60)
        revenue_per_recipient = random.uniform(0.50, 5.00)
        flow["metrics"] = {
            "total_recipients": recipients,
            "total_sent": int(recipients * flow["emails"]),
            "total_delivered": int(recipients * flow["emails"] * random.uniform(0.96, 0.99)),
            "total_opened": int(recipients * flow["emails"] * open_rate),
            "total_clicked": int(recipients * flow["emails"] * click_rate),
            "total_conversions": int(recipients * conv_rate),
            "open_rate": _round2(open_rate * 100),
            "click_rate": _round2(click_rate * 100),
            "conversion_rate": _round2(conv_rate * 100),
            "revenue": _round2(recipients * revenue_per_recipient),
            "revenue_per_recipient": _round2(revenue_per_recipient),
            "unsubscribe_rate": _round2(random.uniform(0.1, 0.5)),
        }
    return flows


def generate_klaviyo_campaigns(n=30) -> list:
    campaign_themes = [
        "New Arrivals: Spring Photo Books",
        "Valentine's Day Gift Guide",
        "Flash Sale: 40% Off Canvas Prints",
        "Mother's Day: Perfect Photo Gifts",
        "Father's Day Blanket Sale",
        "Summer Photo Contest",
        "Back to School Photo Books",
        "Labor Day Sale",
        "Halloween Card Collection",
        "Black Friday Early Access",
        "Cyber Monday Deals",
        "Holiday Gift Guide 2025",
        "Christmas Last Minute Gifts",
        "New Year New Memories",
        "Winter Clearance Sale",
        "Weekly Inspiration: Photo Ideas",
        "Customer Spotlight Stories",
        "Product Update: New Templates",
        "VIP Exclusive: Extra 25% Off",
        "Cart Reminder: Items Waiting",
        "Review Request Follow-Up",
        "Spring Canvas Collection",
        "Photo Book of the Month",
        "Graduation Season Gifts",
        "Anniversary Special",
        "Pet Photo Blanket Collection",
        "Wedding Season Photo Books",
        "Thank You Sale",
        "Free Shipping Weekend",
        "Year in Review Photo Book",
    ]
    campaigns = []
    for i in range(n):
        dt = random.choice(_date_range(90))
        sm = _seasonal_multiplier(dt)
        send_count = random.randint(15000, 120000)
        open_rate = random.uniform(0.20, 0.35)
        click_rate = random.uniform(0.02, 0.05)
        conv_rate = random.uniform(0.005, 0.025)
        # Seasonal campaigns get better engagement
        if any(kw in campaign_themes[i].lower() for kw in ["black friday", "christmas", "holiday", "valentine", "mother"]):
            open_rate *= random.uniform(1.1, 1.3)
            click_rate *= random.uniform(1.1, 1.4)
            conv_rate *= random.uniform(1.2, 1.5)
        open_rate = min(open_rate, 0.55)
        click_rate = min(click_rate, 0.10)
        delivered = int(send_count * random.uniform(0.96, 0.99))
        campaigns.append({
            "campaign_id": f"CMP-{80001 + i}",
            "name": campaign_themes[i],
            "subject_line": campaign_themes[i],
            "send_date": dt.strftime("%Y-%m-%d"),
            "status": "sent",
            "send_count": send_count,
            "delivered": delivered,
            "opened": int(delivered * open_rate),
            "clicked": int(delivered * click_rate),
            "conversions": int(delivered * conv_rate),
            "open_rate": _round2(open_rate * 100),
            "click_rate": _round2(click_rate * 100),
            "conversion_rate": _round2(conv_rate * 100),
            "revenue": _round2(delivered * conv_rate * random.uniform(35, 75) * sm),
            "unsubscribe_rate": _round2(random.uniform(0.05, 0.30)),
            "bounce_rate": _round2(random.uniform(0.5, 3.0)),
            "spam_complaint_rate": _round2(random.uniform(0.01, 0.05)),
        })
    return campaigns


def generate_klaviyo_segments() -> list:
    segments = [
        ("All Subscribers", "all_subscribers", 150000),
        ("Active Engaged (90d)", "opened_or_clicked_90d", 68000),
        ("Highly Engaged", "opened_and_clicked_30d", 22000),
        ("Purchasers - All Time", "has_purchased", 42000),
        ("Repeat Purchasers", "purchased_2_plus", 11000),
        ("High AOV Customers", "aov_over_75", 6500),
        ("VIP Customers", "total_spent_over_200", 3200),
        ("At Risk", "no_open_60d", 35000),
        ("Churned", "no_open_180d", 28000),
        ("New Subscribers (30d)", "subscribed_30d", 8500),
        ("Cart Abandoners", "started_checkout_no_purchase", 12000),
        ("Browse Abandoners", "viewed_product_no_cart", 18000),
        ("US Subscribers", "country_us", 105000),
        ("UK Subscribers", "country_uk", 30000),
        ("Photo Book Buyers", "purchased_photo_books", 15000),
    ]
    result = []
    for name, definition, member_count in segments:
        mc = member_count + random.randint(-int(member_count * 0.05), int(member_count * 0.05))
        result.append({
            "segment_id": f"SEG-{random.randint(10000, 99999)}",
            "name": name,
            "definition": definition,
            "member_count": mc,
            "created_at": (datetime(2026, 3, 31) - timedelta(days=random.randint(30, 400))).strftime("%Y-%m-%d"),
            "updated_at": (datetime(2026, 3, 31) - timedelta(days=random.randint(0, 7))).strftime("%Y-%m-%d"),
            "avg_open_rate": _round2(random.uniform(15, 45)),
            "avg_click_rate": _round2(random.uniform(1.5, 8.0)),
            "avg_revenue_per_member": _round2(random.uniform(1.0, 25.0)),
        })
    return result


def generate_klaviyo_metrics_timeline() -> list:
    """90 days of daily aggregate email metrics."""
    rows = []
    for dt in _date_range(90):
        sm = _seasonal_multiplier(dt)
        # weekday factor: lower on weekends
        wd = dt.weekday()
        wd_factor = 1.0 if wd < 5 else 0.6
        base_sent = int(random.uniform(8000, 25000) * sm * wd_factor)
        delivered = int(base_sent * random.uniform(0.96, 0.99))
        open_rate = random.uniform(0.20, 0.35)
        click_rate = random.uniform(0.02, 0.05)
        opened = int(delivered * open_rate)
        clicked = int(delivered * click_rate)
        bounced = base_sent - delivered
        unsub = int(delivered * random.uniform(0.001, 0.004))
        rev_per_click = random.uniform(2.0, 8.0) * sm
        rows.append({
            "date": dt.strftime("%Y-%m-%d"),
            "sent": base_sent,
            "delivered": delivered,
            "opened": opened,
            "clicked": clicked,
            "bounced": bounced,
            "unsubscribed": unsub,
            "complained": max(0, int(delivered * random.uniform(0.0001, 0.0005))),
            "conversions": max(0, int(clicked * random.uniform(0.08, 0.20))),
            "revenue": _round2(clicked * rev_per_click),
            "open_rate": _round2(open_rate * 100),
            "click_rate": _round2(click_rate * 100),
        })
    return rows


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    summary = {}

    # --- Google Analytics 4 ---
    ga4_dir = OUTPUT_ROOT / "google_analytics"
    _ensure_dir(ga4_dir)

    data = generate_ga4_traffic_overview()
    count = _write_json(ga4_dir / "ga4_traffic_overview.json", data, "GA4 Traffic Overview")
    summary["google_analytics/ga4_traffic_overview.json"] = len(data)

    data = generate_ga4_conversion_events()
    _write_json(ga4_dir / "ga4_conversion_events.json", data, "GA4 Conversion Events")
    summary["google_analytics/ga4_conversion_events.json"] = len(data)

    data = generate_ga4_ecommerce_purchases()
    _write_json(ga4_dir / "ga4_ecommerce_purchases.json", data, "GA4 eCommerce Purchases")
    summary["google_analytics/ga4_ecommerce_purchases.json"] = len(data)

    data = generate_ga4_audience_overview()
    _write_json(ga4_dir / "ga4_audience_overview.json", data, "GA4 Audience Overview")
    summary["google_analytics/ga4_audience_overview.json"] = len(data)

    # --- Google Ads ---
    gads_dir = OUTPUT_ROOT / "google_ads"
    _ensure_dir(gads_dir)

    data = generate_google_ads_campaigns()
    _write_json(gads_dir / "campaigns_performance.json", data, "Google Ads Campaigns")
    summary["google_ads/campaigns_performance.json"] = len(data)

    data = generate_google_ads_ad_groups()
    _write_json(gads_dir / "ad_groups.json", data, "Google Ads Ad Groups")
    summary["google_ads/ad_groups.json"] = len(data)

    data = generate_google_ads_keywords()
    _write_json(gads_dir / "keyword_performance.json", data, "Google Ads Keywords")
    summary["google_ads/keyword_performance.json"] = len(data)

    data = generate_google_ads_search_terms()
    _write_json(gads_dir / "search_terms_report.json", data, "Google Ads Search Terms")
    summary["google_ads/search_terms_report.json"] = len(data)

    # --- Meta Ads ---
    meta_dir = OUTPUT_ROOT / "meta_ads"
    _ensure_dir(meta_dir)

    data = generate_meta_campaigns()
    _write_json(meta_dir / "campaigns.json", data, "Meta Campaigns")
    summary["meta_ads/campaigns.json"] = len(data)

    data = generate_meta_adsets()
    _write_json(meta_dir / "adsets.json", data, "Meta Ad Sets")
    summary["meta_ads/adsets.json"] = len(data)

    data = generate_meta_ads_performance()
    _write_json(meta_dir / "ads_performance.json", data, "Meta Ads Performance")
    summary["meta_ads/ads_performance.json"] = len(data)

    data = generate_meta_audience_insights()
    _write_json(meta_dir / "audience_insights.json", data, "Meta Audience Insights")
    summary["meta_ads/audience_insights.json"] = len(data)

    # --- Klaviyo ---
    klav_dir = OUTPUT_ROOT / "klaviyo"
    _ensure_dir(klav_dir)

    data = generate_klaviyo_flows()
    _write_json(klav_dir / "flows.json", data, "Klaviyo Flows")
    summary["klaviyo/flows.json"] = len(data)

    data = generate_klaviyo_campaigns()
    _write_json(klav_dir / "campaigns.json", data, "Klaviyo Campaigns")
    summary["klaviyo/campaigns.json"] = len(data)

    data = generate_klaviyo_segments()
    _write_json(klav_dir / "segments.json", data, "Klaviyo Segments")
    summary["klaviyo/segments.json"] = len(data)

    data = generate_klaviyo_metrics_timeline()
    _write_json(klav_dir / "metrics_timeline.json", data, "Klaviyo Metrics Timeline")
    summary["klaviyo/metrics_timeline.json"] = len(data)

    # --- Summary ---
    total = sum(summary.values())
    print("=" * 65)
    print("  Marketing API Data Generation Summary")
    print("=" * 65)
    for path, count in summary.items():
        print(f"  {path:<50s} {count:>7,} records")
    print("-" * 65)
    print(f"  {'TOTAL':<50s} {total:>7,} records")
    print("=" * 65)
    print(f"\n  Output directory: {OUTPUT_ROOT}")
    print(f"  Seed: 42 (reproducible)\n")


if __name__ == "__main__":
    main()
