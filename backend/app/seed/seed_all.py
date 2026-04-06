"""
Seed the marketing_intelligence database with realistic B2C eCommerce data.
Run: python -m backend.app.seed.seed_all
"""
import sys
import os
import random
import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from sqlalchemy import text
from sqlalchemy.orm import Session
from backend.app.models import (
    Base, Product, Campaign, DailyCampaignMetric, AdCreative,
    Customer, CustomerEvent, Order, ChannelDailySummary,
)
from backend.app.database import sync_engine

random.seed(42)

# ── Date range ──────────────────────────────────────────────
TODAY = date.today()
START_DATE = TODAY - timedelta(days=365)

# ── Seasonal multipliers (month -> factor) ──────────────────
SEASONAL = {
    1: 1.0, 2: 2.5, 3: 1.2, 4: 1.0, 5: 3.0, 6: 2.0,
    7: 0.8, 8: 1.5, 9: 1.0, 10: 1.2, 11: 3.5, 12: 5.0,
}

CHANNELS = ["google", "meta", "email", "affiliate", "direct"]
SOURCES = ["google_search", "google_shopping", "meta_prospecting", "meta_retargeting",
           "email_campaign", "email_flow", "affiliate", "direct"]
DEVICES = ["mobile", "desktop", "tablet"]
GEOS = ["US", "US", "US", "US", "US", "US", "US", "UK", "UK", "CA"]
SEGMENTS = ["new_single", "new_single", "new_single",
            "gift_buyer", "gift_buyer", "gift_buyer",
            "loyal_repeater", "loyal_repeater",
            "holiday_one_time", "holiday_one_time",
            "lapsed"]
COUPON_CODES = [None, None, None, None, None, None, None,
                "WELCOME10", "SAVE15", "HOLIDAY20", "VDAY20", "MOTHER25", "BFCM30"]


def seed_products(session: Session) -> list[Product]:
    products = [
        # Photo Books
        Product(id=1, name="Hardcover Photo Book 8x8", category="photo_books", base_price=39.99, avg_margin=0.65, bestseller_rank=1, seasonal_peak="christmas", description="Premium hardcover photo book, 8x8 inches, 20-100 pages. Perfect for preserving memories."),
        Product(id=2, name="Softcover Photo Book 6x6", category="photo_books", base_price=19.99, avg_margin=0.60, bestseller_rank=4, seasonal_peak="christmas", description="Affordable softcover photo book, 6x6 inches, great for everyday memories."),
        Product(id=3, name="Lay Flat Photo Book 11x14", category="photo_books", base_price=69.99, avg_margin=0.68, bestseller_rank=6, seasonal_peak="christmas", description="Premium lay-flat binding, large format. Ideal for wedding and travel albums."),
        Product(id=4, name="Mini Photo Book 4x4", category="photo_books", base_price=9.99, avg_margin=0.55, bestseller_rank=12, seasonal_peak="valentines", description="Cute mini photo book, fits in a pocket. Great stocking stuffer."),
        Product(id=5, name="Leather Photo Book 10x10", category="photo_books", base_price=89.99, avg_margin=0.72, bestseller_rank=9, seasonal_peak="christmas", description="Luxury leather-bound photo book with gilded edges."),
        # Blankets
        Product(id=6, name="Photo Blanket 50x60", category="blankets", base_price=59.99, avg_margin=0.70, bestseller_rank=3, seasonal_peak="mothers_day", description="Cozy fleece blanket with your favorite photos. 50x60 inches."),
        Product(id=7, name="Photo Blanket 60x80", category="blankets", base_price=79.99, avg_margin=0.70, bestseller_rank=7, seasonal_peak="mothers_day", description="Large sherpa blanket with photo collage. Queen-size 60x80."),
        Product(id=8, name="Baby Photo Blanket 30x40", category="blankets", base_price=34.99, avg_margin=0.65, bestseller_rank=11, seasonal_peak="christmas", description="Soft baby blanket with newborn photos. Perfect baby shower gift."),
        Product(id=9, name="Woven Photo Blanket 50x60", category="blankets", base_price=69.99, avg_margin=0.68, bestseller_rank=14, seasonal_peak="christmas", description="Woven tapestry-style blanket with photo design."),
        # Wall Art
        Product(id=10, name="Canvas Print 16x20", category="wall_art", base_price=39.99, avg_margin=0.72, bestseller_rank=5, seasonal_peak="valentines", description="Gallery-wrapped canvas print, ready to hang."),
        Product(id=11, name="Canvas Print 24x36", category="wall_art", base_price=59.99, avg_margin=0.72, bestseller_rank=8, seasonal_peak="valentines", description="Large statement canvas for living rooms."),
        Product(id=12, name="Framed Print 11x14", category="wall_art", base_price=29.99, avg_margin=0.65, bestseller_rank=10, seasonal_peak="christmas", description="Classic framed photo print with white mat."),
        Product(id=13, name="Metal Print 12x16", category="wall_art", base_price=49.99, avg_margin=0.70, bestseller_rank=15, seasonal_peak="fathers_day", description="Modern HD metal print with vibrant colors."),
        Product(id=14, name="Acrylic Print 16x20", category="wall_art", base_price=54.99, avg_margin=0.70, bestseller_rank=18, seasonal_peak="valentines", description="Stunning acrylic glass print with depth effect."),
        # Mugs
        Product(id=15, name="Classic Photo Mug 11oz", category="mugs", base_price=14.99, avg_margin=0.60, bestseller_rank=2, seasonal_peak="christmas", description="Ceramic mug with wraparound photo print."),
        Product(id=16, name="Magic Color Changing Mug", category="mugs", base_price=19.99, avg_margin=0.62, bestseller_rank=13, seasonal_peak="christmas", description="Heat-activated mug that reveals your photo with hot liquid."),
        Product(id=17, name="Travel Photo Mug 15oz", category="mugs", base_price=24.99, avg_margin=0.58, bestseller_rank=16, seasonal_peak="fathers_day", description="Insulated travel mug with lid and photo."),
        Product(id=18, name="Latte Mug Set (2)", category="mugs", base_price=29.99, avg_margin=0.60, bestseller_rank=19, seasonal_peak="valentines", description="Set of 2 tall latte mugs with matching photos."),
        # Cards
        Product(id=19, name="Greeting Card Pack (20)", category="cards", base_price=24.99, avg_margin=0.65, bestseller_rank=17, seasonal_peak="christmas", description="20 personalized greeting cards with envelopes."),
        Product(id=20, name="Thank You Cards (10)", category="cards", base_price=14.99, avg_margin=0.62, bestseller_rank=20, seasonal_peak="christmas", description="Elegant thank you cards with your photo."),
        Product(id=21, name="Holiday Card Set (25)", category="cards", base_price=29.99, avg_margin=0.65, bestseller_rank=22, seasonal_peak="christmas", description="Christmas/holiday photo cards with red envelopes."),
        Product(id=22, name="Invitation Cards (50)", category="cards", base_price=39.99, avg_margin=0.60, bestseller_rank=24, seasonal_peak="christmas", description="Custom invitation cards for any occasion."),
        # Calendars
        Product(id=23, name="Wall Calendar 12x12", category="calendars", base_price=24.99, avg_margin=0.65, bestseller_rank=21, seasonal_peak="christmas", description="12-month wall calendar with your photos."),
        Product(id=24, name="Desk Calendar 6x4", category="calendars", base_price=14.99, avg_margin=0.60, bestseller_rank=23, seasonal_peak="christmas", description="Flip desk calendar with monthly photos."),
        Product(id=25, name="Poster Calendar 18x24", category="calendars", base_price=19.99, avg_margin=0.62, bestseller_rank=25, seasonal_peak="christmas", description="Single-sheet poster calendar with large photo."),
        # Gifts
        Product(id=26, name="Photo Puzzle 500pc", category="gifts", base_price=29.99, avg_margin=0.65, bestseller_rank=26, seasonal_peak="christmas", description="500-piece jigsaw puzzle made from your photo."),
        Product(id=27, name="Photo Keychain", category="gifts", base_price=9.99, avg_margin=0.55, bestseller_rank=27, seasonal_peak="valentines", description="Custom metal keychain with your photo."),
        Product(id=28, name="Photo Phone Case", category="gifts", base_price=19.99, avg_margin=0.60, bestseller_rank=28, seasonal_peak="christmas", description="Custom phone case with your photo for iPhone/Samsung."),
        Product(id=29, name="Photo Coaster Set (4)", category="gifts", base_price=24.99, avg_margin=0.62, bestseller_rank=29, seasonal_peak="christmas", description="Set of 4 ceramic coasters with photos."),
        Product(id=30, name="Photo Ornament", category="gifts", base_price=12.99, avg_margin=0.58, bestseller_rank=30, seasonal_peak="christmas", description="Custom Christmas ornament with your photo."),
    ]
    session.add_all(products)
    session.flush()
    return products


def seed_campaigns(session: Session) -> list[Campaign]:
    campaigns = [
        # Google (5)
        Campaign(id=1, platform="google", campaign_name="US_Search_PhotoBooks_Brand", type="search", status="active", daily_budget=500, start_date=START_DATE, target_audience="brand_searchers"),
        Campaign(id=2, platform="google", campaign_name="US_Shopping_AllProducts", type="shopping", status="active", daily_budget=1200, start_date=START_DATE, target_audience="shopping_intenders"),
        Campaign(id=3, platform="google", campaign_name="US_Search_Blankets_Generic", type="search", status="active", daily_budget=400, start_date=START_DATE, target_audience="blanket_gift_searchers"),
        Campaign(id=4, platform="google", campaign_name="US_Display_Retargeting", type="display", status="active", daily_budget=300, start_date=START_DATE, target_audience="site_visitors_30d"),
        Campaign(id=5, platform="google", campaign_name="UK_Shopping_AllProducts", type="shopping", status="active", daily_budget=600, start_date=START_DATE, target_audience="uk_shoppers"),
        # Meta (6)
        Campaign(id=6, platform="meta", campaign_name="US_Prospecting_Blankets", type="prospecting", status="active", daily_budget=800, start_date=START_DATE, target_audience="lookalike_purchasers_1pct"),
        Campaign(id=7, platform="meta", campaign_name="US_Retargeting_CartAbandoners", type="retarget", status="active", daily_budget=300, start_date=START_DATE, target_audience="cart_abandon_7d"),
        Campaign(id=8, platform="meta", campaign_name="US_Prospecting_PhotoBooks", type="prospecting", status="active", daily_budget=600, start_date=START_DATE, target_audience="interest_photography"),
        Campaign(id=9, platform="meta", campaign_name="UK_Mothers_Day_Push", type="seasonal", status="ended", daily_budget=1500, start_date=START_DATE, end_date=START_DATE + timedelta(days=60), target_audience="women_25_54_uk"),
        Campaign(id=10, platform="meta", campaign_name="US_Holiday_Gift_Guide", type="seasonal", status="active", daily_budget=2000, start_date=START_DATE + timedelta(days=200), target_audience="gift_buyers_holiday"),
        Campaign(id=11, platform="meta", campaign_name="US_Retargeting_Viewers", type="retarget", status="active", daily_budget=250, start_date=START_DATE, target_audience="product_viewers_14d"),
        # Email (4)
        Campaign(id=12, platform="email", campaign_name="Welcome_Series_Flow", type="automation", status="active", daily_budget=0, start_date=START_DATE, target_audience="new_subscribers"),
        Campaign(id=13, platform="email", campaign_name="Abandoned_Cart_Recovery", type="automation", status="active", daily_budget=0, start_date=START_DATE, target_audience="cart_abandoners"),
        Campaign(id=14, platform="email", campaign_name="Post_Purchase_CrossSell", type="automation", status="active", daily_budget=0, start_date=START_DATE, target_audience="recent_buyers"),
        Campaign(id=15, platform="email", campaign_name="Win_Back_Lapsed", type="automation", status="active", daily_budget=0, start_date=START_DATE, target_audience="lapsed_90d"),
        # Affiliate (3)
        Campaign(id=16, platform="affiliate", campaign_name="ShareASale_US_General", type="affiliate", status="active", daily_budget=0, start_date=START_DATE, target_audience="affiliate_audiences"),
        Campaign(id=17, platform="affiliate", campaign_name="Influencer_Instagram", type="influencer", status="active", daily_budget=0, start_date=START_DATE, target_audience="influencer_followers"),
        Campaign(id=18, platform="affiliate", campaign_name="CouponSites_US", type="affiliate", status="paused", daily_budget=0, start_date=START_DATE, target_audience="coupon_seekers"),
        # Direct (2) — organic/direct traffic "campaigns" for tracking
        Campaign(id=19, platform="direct", campaign_name="Organic_Search_Traffic", type="organic", status="active", daily_budget=0, start_date=START_DATE, target_audience="organic_visitors"),
        Campaign(id=20, platform="direct", campaign_name="Direct_Type_In_Traffic", type="direct", status="active", daily_budget=0, start_date=START_DATE, target_audience="direct_visitors"),
    ]
    session.add_all(campaigns)
    session.flush()
    return campaigns


def seed_creatives(session: Session) -> list[AdCreative]:
    creatives = []
    creative_id = 100
    creative_data = {
        1: [("brand_search_v3", "text", "Printerpix Photo Books - 40% Off"),
            ("brand_search_v4", "text", "Custom Photo Books | From $19.99"),
            ("brand_search_v5", "text", "Personalized Photo Books - Free Shipping")],
        2: [("shopping_all_feed_v1", "shopping", "All Products Feed"),
            ("shopping_bestsellers_v1", "shopping", "Bestsellers Only Feed"),
            ("shopping_seasonal_v1", "shopping", "Seasonal Products Feed")],
        6: [("blanket_lifestyle_A", "image", "Wrap Up In Memories"),
            ("blanket_lifestyle_B", "image", "The Perfect Gift"),
            ("blanket_ugc_video", "video", "See What Customers Are Saying")],
        7: [("cart_abandon_dynamic_v1", "dynamic", "You Left Something Behind"),
            ("cart_abandon_discount_v1", "image", "Complete Your Order - 10% Off"),
            ("cart_abandon_urgency_v1", "image", "Still Thinking? Items Selling Fast")],
        8: [("photobook_carousel_A", "carousel", "Create Your Story"),
            ("photobook_video_demo", "video", "See How Easy It Is"),
            ("photobook_ugc_review", "video", "Real Customers Love Their Books")],
        10: [("holiday_gift_emotional", "video", "For The People Who Mean Everything"),
             ("holiday_gift_deals", "image", "Holiday Deals - Up to 50% Off"),
             ("holiday_gift_carousel", "carousel", "Gift Ideas For Everyone")],
    }
    for campaign_id, items in creative_data.items():
        for name, fmt, headline in items:
            creative_id += 1
            age_days = random.randint(10, 120)
            creatives.append(AdCreative(
                id=creative_id, campaign_id=campaign_id, creative_name=name,
                format=fmt, headline=headline, status="active",
                created_date=TODAY - timedelta(days=age_days),
            ))
    session.add_all(creatives)
    session.flush()
    return creatives


def seed_customers(session: Session) -> list[Customer]:
    customers = []
    first_names = ["Emma", "Liam", "Olivia", "Noah", "Ava", "James", "Sophia", "William",
                   "Isabella", "Oliver", "Mia", "Benjamin", "Charlotte", "Elijah", "Amelia",
                   "Lucas", "Harper", "Mason", "Evelyn", "Logan", "Sarah", "Mike", "Jessica",
                   "David", "Ashley", "Daniel", "Jennifer", "Matthew", "Amanda", "Andrew"]
    last_initials = list("abcdefghijklmnopqrstuvwxyz")
    channels = ["google_search", "meta_ad", "email", "direct", "affiliate", "google_shopping"]

    for i in range(500):
        cid = 4001 + i
        seg = random.choice(SEGMENTS)
        fname = random.choice(first_names)
        linit = random.choice(last_initials)
        geo = random.choice(GEOS)
        dev = random.choices(DEVICES, weights=[60, 30, 10])[0]
        chan = random.choice(channels)

        if seg == "new_single":
            n_orders = 1
            first_o = TODAY - timedelta(days=random.randint(1, 90))
        elif seg == "gift_buyer":
            n_orders = random.randint(2, 5)
            first_o = TODAY - timedelta(days=random.randint(90, 300))
        elif seg == "loyal_repeater":
            n_orders = random.randint(5, 12)
            first_o = TODAY - timedelta(days=random.randint(200, 365))
        elif seg == "holiday_one_time":
            n_orders = 1
            first_o = date(TODAY.year - 1, 12, random.randint(1, 25))
        else:  # lapsed
            n_orders = random.randint(1, 4)
            first_o = TODAY - timedelta(days=random.randint(200, 365))

        avg_price = random.uniform(20, 70)
        total = round(avg_price * n_orders, 2)
        last_o = first_o + timedelta(days=max(0, random.randint(0, (TODAY - first_o).days)))
        if seg == "lapsed":
            last_o = TODAY - timedelta(days=random.randint(120, 250))

        customers.append(Customer(
            id=cid, email=f"{fname.lower()}.{linit}{cid}@email.com",
            first_order=first_o, last_order=last_o, total_orders=n_orders,
            total_spent=Decimal(str(total)), aov=Decimal(str(round(avg_price, 2))),
            ltv=Decimal(str(round(total * 1.3, 2))),
            segment=seg, preferred_channel=chan, geo=geo, device=dev,
        ))
    session.add_all(customers)
    session.flush()
    return customers


def seed_orders(session: Session, customers: list[Customer], products: list[Product]) -> list[Order]:
    orders = []
    order_id = 10000
    product_list = [(p.id, p.name, float(p.base_price)) for p in products]

    for cust in customers:
        for _ in range(cust.total_orders):
            order_id += 1
            # Pick a random date between first and last order
            days_range = max(1, (cust.last_order - cust.first_order).days)
            order_date = cust.first_order + timedelta(days=random.randint(0, days_range))

            pid, pname, price = random.choice(product_list)
            qty = random.choices([1, 2, 3], weights=[70, 20, 10])[0]
            total = round(price * qty, 2)
            coupon = random.choice(COUPON_CODES)
            discount = 0
            if coupon:
                pct = int("".join(c for c in coupon if c.isdigit())) / 100
                discount = round(total * pct, 2)
                total = round(total - discount, 2)

            source = random.choice(SOURCES)
            is_gift = cust.segment == "gift_buyer" and random.random() > 0.3

            orders.append(Order(
                id=order_id, customer_id=cust.id, date=order_date,
                product_id=pid, product_name=pname, quantity=qty,
                unit_price=Decimal(str(price)), total=Decimal(str(total)),
                coupon_code=coupon, source=source,
                device=random.choices(DEVICES, weights=[60, 30, 10])[0],
                shipping_address_differs=is_gift,
            ))
    session.add_all(orders)
    session.flush()
    return orders


def seed_daily_metrics(session: Session, campaigns: list[Campaign]):
    """Generate 365 days of metrics per active campaign with realistic patterns."""
    metrics = []
    channel_agg = {}  # (date, channel) -> aggregated values

    # Base performance by campaign type
    BASE_PERF = {
        "search":      {"ctr": 3.0, "cvr": 4.5, "cpc": 1.20, "roas": 4.5},
        "shopping":    {"ctr": 2.5, "cvr": 3.5, "cpc": 0.80, "roas": 4.0},
        "prospecting": {"ctr": 1.2, "cvr": 1.5, "cpc": 0.60, "roas": 2.0},
        "retarget":    {"ctr": 2.8, "cvr": 6.0, "cpc": 0.50, "roas": 7.0},
        "seasonal":    {"ctr": 1.8, "cvr": 2.5, "cpc": 0.70, "roas": 3.0},
        "display":     {"ctr": 0.8, "cvr": 1.2, "cpc": 0.40, "roas": 2.5},
        "automation":  {"ctr": 15.0, "cvr": 8.0, "cpc": 0, "roas": 999},
        "affiliate":   {"ctr": 2.0, "cvr": 3.0, "cpc": 0, "roas": 4.0},
        "influencer":  {"ctr": 3.5, "cvr": 2.0, "cpc": 0, "roas": 3.5},
        "organic":     {"ctr": 5.0, "cvr": 3.0, "cpc": 0, "roas": 999},
        "direct":      {"ctr": 0, "cvr": 5.0, "cpc": 0, "roas": 999},
    }

    for camp in campaigns:
        base = BASE_PERF.get(camp.type, BASE_PERF["search"])
        budget = float(camp.daily_budget)
        channel = camp.platform

        for day_offset in range(366):
            d = START_DATE + timedelta(days=day_offset)

            # Skip if campaign not active on this date
            if camp.end_date and d > camp.end_date:
                continue
            if camp.status == "paused" and d > TODAY - timedelta(days=30):
                continue

            seasonal_mult = SEASONAL.get(d.month, 1.0)
            # Add daily noise
            noise = random.uniform(0.85, 1.15)
            # Weekend slight dip for B2C (still good, just slightly less)
            dow_mult = 0.9 if d.weekday() >= 5 else 1.0

            # Deliberate anomaly: Meta Prospecting CPA spike in last 7 days
            anomaly_mult = 1.0
            if camp.id == 6 and (TODAY - d).days <= 7:
                anomaly_mult = 1.8  # 80% CPA increase

            combined = seasonal_mult * noise * dow_mult

            if budget > 0:
                spend = round(budget * combined * random.uniform(0.9, 1.0), 2)
                cpc = round(base["cpc"] * noise * anomaly_mult, 2)
                clicks = max(1, int(spend / max(cpc, 0.01)))
                ctr = round(base["ctr"] * noise / anomaly_mult, 2)
                impressions = max(clicks, int(clicks / max(ctr / 100, 0.001)))
                cvr = base["cvr"] * noise / anomaly_mult
                conversions = max(0, int(clicks * cvr / 100))
                aov_val = random.uniform(35, 65)
                revenue = round(conversions * aov_val, 2)
                roas = round(revenue / max(spend, 0.01), 2)
                cpa = round(spend / max(conversions, 1), 2)
                aov_out = round(revenue / max(conversions, 1), 2)
            else:
                # Email, affiliate, organic, direct — no spend
                spend = 0
                cpc = 0
                impressions = int(random.uniform(5000, 30000) * combined)
                ctr = round(base["ctr"] * noise, 2)
                clicks = int(impressions * ctr / 100)
                cvr = base["cvr"] * noise
                conversions = max(0, int(clicks * cvr / 100))
                aov_val = random.uniform(40, 65)
                revenue = round(conversions * aov_val, 2)
                roas = 0
                cpa = 0
                aov_out = round(revenue / max(conversions, 1), 2)
                # Affiliate has commission as "spend"
                if channel == "affiliate":
                    spend = round(revenue * 0.12, 2)  # 12% commission
                    roas = round(revenue / max(spend, 0.01), 2)
                    cpa = round(spend / max(conversions, 1), 2)

            cart_adds = int(conversions * random.uniform(1.5, 2.5))
            checkout_starts = int(conversions * random.uniform(1.1, 1.4))

            metrics.append(DailyCampaignMetric(
                date=d, campaign_id=camp.id, impressions=impressions,
                clicks=clicks, ctr=ctr, cpc=Decimal(str(cpc)),
                spend=Decimal(str(spend)), conversions=conversions,
                revenue=Decimal(str(revenue)), roas=roas,
                cpa=Decimal(str(cpa)), aov=Decimal(str(aov_out)),
                cart_adds=cart_adds, checkout_starts=checkout_starts,
            ))

            # Aggregate for channel summary
            key = (d, channel)
            if key not in channel_agg:
                channel_agg[key] = {"spend": 0, "revenue": 0, "orders": 0, "new": 0, "ret": 0}
            channel_agg[key]["spend"] += spend
            channel_agg[key]["revenue"] += revenue
            channel_agg[key]["orders"] += conversions
            channel_agg[key]["new"] += int(conversions * 0.6)
            channel_agg[key]["ret"] += int(conversions * 0.4)

    # Batch insert metrics
    session.add_all(metrics)
    session.flush()
    print(f"  Seeded {len(metrics)} daily campaign metrics")

    # Build channel daily summary from aggregated data
    summaries = []
    for (d, channel), vals in channel_agg.items():
        sp = vals["spend"]
        rev = vals["revenue"]
        ords = vals["orders"]
        roas_val = round(rev / max(sp, 0.01), 2) if sp > 0 else 0
        cpa_val = round(sp / max(ords, 1), 2) if sp > 0 else 0
        aov_val = round(rev / max(ords, 1), 2) if ords > 0 else 0
        summaries.append(ChannelDailySummary(
            date=d, channel=channel, total_spend=Decimal(str(round(sp, 2))),
            total_revenue=Decimal(str(round(rev, 2))), orders=ords,
            new_customers=vals["new"], returning_customers=vals["ret"],
            roas=roas_val, blended_cpa=Decimal(str(cpa_val)),
            aov=Decimal(str(aov_val)),
        ))
    session.add_all(summaries)
    session.flush()
    print(f"  Seeded {len(summaries)} channel daily summaries")


def seed_events(session: Session, orders: list[Order]):
    """Generate customer events (funnel steps) for each order + abandoned sessions."""
    events = []
    event_id = 0
    pages_by_category = {
        "photo_books": "/photo-books", "blankets": "/blankets", "wall_art": "/wall-art",
        "mugs": "/mugs", "cards": "/cards", "calendars": "/calendars", "gifts": "/gifts",
    }

    # Completed purchase funnels
    for order in orders:
        event_id += 1
        sid = str(uuid.uuid4())[:12]
        base_time = datetime.combine(order.date, datetime.min.time()) + timedelta(
            hours=random.randint(8, 22), minutes=random.randint(0, 59))

        steps = [
            ("page_view", "/", 0),
            ("page_view", f"/category/{order.product_name.split()[0].lower()}", random.randint(15, 60)),
            ("product_view", f"/product/{order.product_id}", random.randint(20, 90)),
            ("add_to_cart", f"/product/{order.product_id}", random.randint(10, 45)),
            ("begin_checkout", "/checkout", random.randint(15, 60)),
            ("purchase", "/order-confirmation", random.randint(30, 180)),
        ]
        for evt_type, page, sec_offset in steps:
            base_time += timedelta(seconds=sec_offset)
            events.append(CustomerEvent(
                customer_id=order.customer_id, session_id=sid,
                timestamp=base_time, event_type=evt_type,
                page=page, product_id=order.product_id if "product" in page else None,
                device=order.device, source=order.source,
            ))

    # Abandoned sessions (roughly 2x the orders — most visitors don't buy)
    for _ in range(len(orders) * 2):
        event_id += 1
        sid = str(uuid.uuid4())[:12]
        d = START_DATE + timedelta(days=random.randint(0, 365))
        base_time = datetime.combine(d, datetime.min.time()) + timedelta(
            hours=random.randint(8, 22), minutes=random.randint(0, 59))
        src = random.choice(SOURCES)
        dev = random.choices(DEVICES, weights=[60, 30, 10])[0]
        cust_id = random.randint(4001, 4500)
        prod_id = random.randint(1, 30)

        # Random exit point
        exit_at = random.choices(
            ["page_view", "product_view", "add_to_cart", "begin_checkout"],
            weights=[40, 30, 20, 10]
        )[0]

        funnel = [
            ("page_view", "/"),
            ("product_view", f"/product/{prod_id}"),
            ("add_to_cart", f"/product/{prod_id}"),
            ("begin_checkout", "/checkout"),
        ]
        for evt_type, page in funnel:
            base_time += timedelta(seconds=random.randint(10, 60))
            events.append(CustomerEvent(
                customer_id=cust_id, session_id=sid,
                timestamp=base_time, event_type=evt_type,
                page=page, product_id=prod_id if "product" in page else None,
                device=dev, source=src,
            ))
            if evt_type == exit_at:
                break

    # Batch insert
    session.add_all(events)
    session.flush()
    print(f"  Seeded {len(events)} customer events")


def seed_chromadb(product_dicts: list[dict]):
    """Load products into ChromaDB for RAG."""
    import chromadb
    from backend.app.config import settings

    client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
    try:
        client.delete_collection("products")
    except Exception:
        pass

    collection = client.create_collection("products")
    docs = []
    ids = []
    metadatas = []
    for p in product_dicts:
        docs.append(f"{p['name']} - {p['category']} - ${p['base_price']} - {p['description']} - Peak season: {p['seasonal_peak']}")
        ids.append(str(p["id"]))
        metadatas.append({
            "name": p["name"], "category": p["category"],
            "price": p["base_price"], "margin": p["avg_margin"],
            "seasonal_peak": p["seasonal_peak"] or "",
        })
    collection.add(documents=docs, ids=ids, metadatas=metadatas)
    print(f"  Seeded {len(docs)} products into ChromaDB")


def main():
    print("=" * 60)
    print("Seeding Marketing Intelligence Database")
    print("=" * 60)

    # Drop and recreate all tables
    print("\n1. Creating tables...")
    Base.metadata.drop_all(sync_engine)
    Base.metadata.create_all(sync_engine)
    print("   Done.")

    with Session(sync_engine) as session:
        print("\n2. Seeding products...")
        products = seed_products(session)
        # Extract product data as dicts for ChromaDB (before session closes)
        product_dicts = [
            {"id": p.id, "name": p.name, "category": p.category,
             "base_price": float(p.base_price), "avg_margin": float(p.avg_margin),
             "seasonal_peak": p.seasonal_peak, "description": p.description}
            for p in products
        ]
        print(f"   Seeded {len(products)} products")

        print("\n3. Seeding campaigns...")
        campaigns = seed_campaigns(session)
        print(f"   Seeded {len(campaigns)} campaigns")

        print("\n4. Seeding ad creatives...")
        creatives = seed_creatives(session)
        print(f"   Seeded {len(creatives)} ad creatives")

        print("\n5. Seeding customers...")
        customers = seed_customers(session)
        print(f"   Seeded {len(customers)} customers")

        print("\n6. Seeding orders...")
        orders = seed_orders(session, customers, products)
        print(f"   Seeded {len(orders)} orders")

        print("\n7. Seeding daily metrics & channel summaries...")
        seed_daily_metrics(session, campaigns)

        print("\n8. Seeding customer events...")
        seed_events(session, orders)

        session.commit()
        print("\n9. All database seeding complete!")

    print("\n10. Seeding ChromaDB vector store...")
    seed_chromadb(product_dicts)

    print("\n" + "=" * 60)
    print("SEEDING COMPLETE!")
    print("=" * 60)


if __name__ == "__main__":
    main()
