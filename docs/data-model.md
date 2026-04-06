# Data Model

Complete data model documentation for the AI Marketing Intelligence Platform.

---

## Entity Relationship Diagram

```
+---------------------------+          +----------------------------------+
|        campaigns          |          |     daily_campaign_metrics       |
|---------------------------|          |----------------------------------|
| id          INTEGER   PK  |---+     | id           INTEGER   PK (auto)|
| platform    VARCHAR(50)   |   |     | date         DATE               |
| campaign_name VARCHAR(255)|   +----<| campaign_id  INTEGER   FK       |
| type        VARCHAR(50)   |         | impressions  INTEGER            |
| status      VARCHAR(20)   |         | clicks       INTEGER            |
| daily_budget NUMERIC(10,2)|         | ctr          FLOAT              |
| start_date  DATE          |         | cpc          NUMERIC(10,2)      |
| end_date    DATE (null)   |         | spend        NUMERIC(10,2)      |
| target_audience VARCHAR   |         | conversions  INTEGER            |
+---------------------------+         | revenue      NUMERIC(10,2)      |
             |                        | roas         FLOAT              |
             v                        | cpa          NUMERIC(10,2)      |
+---------------------------+         | aov          NUMERIC(10,2)      |
|       ad_creatives        |         | cart_adds    INTEGER            |
|---------------------------|         | checkout_starts INTEGER         |
| id           INTEGER  PK  |         +----------------------------------+
| campaign_id  INTEGER  FK  |
| creative_name VARCHAR(255)|
| format       VARCHAR(50)  |
| headline     VARCHAR(500) |         +----------------------------------+
| image_url    VARCHAR(500) |         |          products                |
| status       VARCHAR(20)  |         |----------------------------------|
| created_date DATE         |         | id           INTEGER   PK       |
+---------------------------+         | name         VARCHAR(255)       |
                                      | category     VARCHAR(100)       |
                                      | base_price   NUMERIC(10,2)      |
+---------------------------+         | avg_margin   FLOAT              |
|        customers          |         | bestseller_rank INTEGER         |
|---------------------------|         | seasonal_peak VARCHAR(100)      |
| id          INTEGER   PK  |         | description  TEXT               |
| email       VARCHAR(255)  |         +----------------------------------+
| first_order DATE          |
| last_order  DATE          |         +----------------------------------+
| total_orders INTEGER      |         |           orders                 |
| total_spent NUMERIC(10,2) |         |----------------------------------|
| aov         NUMERIC(10,2) |---+----<| id             INTEGER   PK     |
| ltv         NUMERIC(10,2) |   |     | customer_id    INTEGER          |
| segment     VARCHAR(50)   |   |     | date           DATE             |
| preferred_channel VARCHAR |   |     | product_id     INTEGER          |
| geo         VARCHAR(10)   |   |     | product_name   VARCHAR(255)     |
| device      VARCHAR(20)   |   |     | quantity       INTEGER          |
+---------------------------+   |     | unit_price     NUMERIC(10,2)    |
             |                  |     | total          NUMERIC(10,2)    |
             v                  |     | coupon_code    VARCHAR(50)      |
+---------------------------+   |     | source         VARCHAR(50)      |
|     customer_events       |   |     | device         VARCHAR(20)      |
|---------------------------|   |     | shipping_address_differs BOOL   |
| id          INTEGER PK    |---+     +----------------------------------+
| customer_id INTEGER       |
| session_id  VARCHAR(50)   |
| timestamp   DATETIME      |         +----------------------------------+
| event_type  VARCHAR(50)   |         |   channel_daily_summary          |
| page        VARCHAR(255)  |         |----------------------------------|
| product_id  INTEGER       |         | id              INTEGER PK      |
| device      VARCHAR(20)   |         | date            DATE            |
| source      VARCHAR(50)   |         | channel         VARCHAR(50)     |
+---------------------------+         | total_spend     NUMERIC(10,2)   |
                                      | total_revenue   NUMERIC(10,2)   |
                                      | orders          INTEGER         |
                                      | new_customers   INTEGER         |
                                      | returning_customers INTEGER     |
                                      | roas            FLOAT           |
                                      | blended_cpa     NUMERIC(10,2)   |
                                      | aov             NUMERIC(10,2)   |
                                      +----------------------------------+
```

---

## Table Descriptions

### 1. `campaigns`

Marketing campaigns running across all channels. Each campaign has a platform, type, budget, and target audience.

| Column | Type | Nullable | Description |
|:-------|:-----|:---------|:------------|
| `id` | INTEGER | PK | Campaign identifier |
| `platform` | VARCHAR(50) | No | `google`, `meta`, `email`, `affiliate`, `direct` |
| `campaign_name` | VARCHAR(255) | No | Human-readable campaign name |
| `type` | VARCHAR(50) | No | `search`, `shopping`, `prospecting`, `retarget`, `seasonal`, `display`, `automation`, `affiliate`, `influencer`, `organic`, `direct` |
| `status` | VARCHAR(20) | No | `active`, `paused`, `ended` |
| `daily_budget` | NUMERIC(10,2) | No | Daily spend limit in USD (0 for email/organic) |
| `start_date` | DATE | No | Campaign start date |
| `end_date` | DATE | Yes | NULL for evergreen campaigns |
| `target_audience` | VARCHAR(255) | Yes | Audience targeting descriptor |

**Sample Data:**

| id | platform | campaign_name | type | status | daily_budget | target_audience |
|:---|:---------|:--------------|:-----|:-------|:-------------|:----------------|
| 1 | google | US_Search_PhotoBooks_Brand | search | active | $500 | brand_searchers |
| 2 | google | US_Shopping_AllProducts | shopping | active | $1,200 | shopping_intenders |
| 6 | meta | US_Prospecting_Blankets | prospecting | active | $800 | lookalike_purchasers_1pct |
| 7 | meta | US_Retargeting_CartAbandoners | retarget | active | $300 | cart_abandon_7d |
| 12 | email | Welcome_Series_Flow | automation | active | $0 | new_subscribers |
| 16 | affiliate | ShareASale_US_General | affiliate | active | $0 | affiliate_audiences |

**Seeded:** 20 campaigns (5 Google, 6 Meta, 4 Email, 3 Affiliate, 2 Direct)

---

### 2. `daily_campaign_metrics`

Core analytics table. One row per campaign per day. This is the primary data source for the Budget and Campaign Health agents.

| Column | Type | Nullable | Description |
|:-------|:-----|:---------|:------------|
| `id` | INTEGER | PK (auto) | Auto-increment identifier |
| `date` | DATE | No | Metric date |
| `campaign_id` | INTEGER | No (FK) | References `campaigns.id` |
| `impressions` | INTEGER | No | Number of ad impressions |
| `clicks` | INTEGER | No | Number of clicks |
| `ctr` | FLOAT | No | Click-through rate (%) |
| `cpc` | NUMERIC(10,2) | No | Cost per click ($) |
| `spend` | NUMERIC(10,2) | No | Total daily spend ($) |
| `conversions` | INTEGER | No | Number of purchase conversions |
| `revenue` | NUMERIC(10,2) | No | Revenue generated ($) |
| `roas` | FLOAT | No | Return on ad spend (revenue/spend) |
| `cpa` | NUMERIC(10,2) | No | Cost per acquisition ($) |
| `aov` | NUMERIC(10,2) | No | Average order value ($) |
| `cart_adds` | INTEGER | No | Number of add-to-cart events |
| `checkout_starts` | INTEGER | No | Number of checkout initiations |

**Sample Data (2026-03-15, Google Shopping):**

| date | campaign_id | impressions | clicks | ctr | spend | conversions | revenue | roas | cpa |
|:-----|:------------|:-----------|:-------|:----|:------|:-----------|:--------|:-----|:----|
| 2026-03-15 | 2 | 48,000 | 1,200 | 2.50% | $960.00 | 42 | $3,840.00 | 4.00 | $22.86 |

**Seeded:** ~7,300 rows (20 campaigns x 366 days, minus ended/paused campaigns)

---

### 3. `ad_creatives`

Individual ads within campaigns. Used for creative fatigue detection.

| Column | Type | Nullable | Description |
|:-------|:-----|:---------|:------------|
| `id` | INTEGER | PK | Creative identifier |
| `campaign_id` | INTEGER | No (FK) | References `campaigns.id` |
| `creative_name` | VARCHAR(255) | No | Human-readable name |
| `format` | VARCHAR(50) | No | `text`, `image`, `video`, `carousel`, `dynamic`, `shopping` |
| `headline` | VARCHAR(500) | Yes | Ad headline copy |
| `image_url` | VARCHAR(500) | Yes | URL to creative asset |
| `status` | VARCHAR(20) | No | `active`, `paused` |
| `created_date` | DATE | No | Date the creative was made |

**Sample Data:**

| id | campaign_id | creative_name | format | headline |
|:---|:------------|:--------------|:-------|:---------|
| 101 | 1 | brand_search_v3 | text | Printerpix Photo Books - 40% Off |
| 104 | 6 | blanket_lifestyle_A | image | Wrap Up In Memories |
| 105 | 6 | blanket_lifestyle_B | image | The Perfect Gift |
| 106 | 6 | blanket_ugc_video | video | See What Customers Are Saying |

**Seeded:** 18 creatives across 6 campaigns

---

### 4. `customers`

Customer profiles built from order history and behavior.

| Column | Type | Nullable | Description |
|:-------|:-----|:---------|:------------|
| `id` | INTEGER | PK | Customer identifier (starts at 4001) |
| `email` | VARCHAR(255) | No (unique) | Customer email address |
| `first_order` | DATE | Yes | Date of first purchase |
| `last_order` | DATE | Yes | Date of most recent purchase |
| `total_orders` | INTEGER | No | Lifetime order count |
| `total_spent` | NUMERIC(10,2) | No | Lifetime revenue ($) |
| `aov` | NUMERIC(10,2) | No | Average order value ($) |
| `ltv` | NUMERIC(10,2) | No | Predicted lifetime value ($) |
| `segment` | VARCHAR(50) | No | Customer segment (see below) |
| `preferred_channel` | VARCHAR(50) | Yes | Best marketing channel |
| `geo` | VARCHAR(10) | Yes | Geographic region (US, UK, CA) |
| `device` | VARCHAR(20) | Yes | Primary device (mobile, desktop, tablet) |

**Segments:**

| Segment | Description | Typical Orders | Marketing Strategy |
|:--------|:------------|:---------------|:-------------------|
| `new_single` | First-time buyers, 1 order | 1 | Nurture to repeat |
| `gift_buyer` | Buys gifts for others, ships to different addresses | 2-5 | Seasonal campaigns |
| `loyal_repeater` | High frequency, high LTV | 5-12 | Loyalty/VIP programs |
| `holiday_one_time` | Bought once during a holiday | 1 | Win-back campaigns |
| `lapsed` | Previously active, no order in 60+ days | 1-4 | Re-engagement |

**Sample Data:**

| id | email | segment | total_orders | total_spent | ltv | preferred_channel |
|:---|:------|:--------|:-------------|:------------|:----|:------------------|
| 4001 | emma.a4001@email.com | gift_buyer | 3 | $165.00 | $214.50 | email |
| 4002 | mike.t4002@email.com | new_single | 1 | $29.99 | $38.99 | google_search |
| 4003 | olivia.w4003@email.com | loyal_repeater | 8 | $520.00 | $676.00 | direct |

**Seeded:** 500 customers

---

### 5. `orders`

Transaction-level data. Every purchase.

| Column | Type | Nullable | Description |
|:-------|:-----|:---------|:------------|
| `id` | INTEGER | PK | Order identifier (starts at 10001) |
| `customer_id` | INTEGER | No | References `customers.id` |
| `date` | DATE | No | Order date |
| `product_id` | INTEGER | No | References `products.id` |
| `product_name` | VARCHAR(255) | Yes | Denormalized product name |
| `quantity` | INTEGER | No | Items purchased (1-3) |
| `unit_price` | NUMERIC(10,2) | No | Price per unit ($) |
| `total` | NUMERIC(10,2) | No | Order total after discounts ($) |
| `coupon_code` | VARCHAR(50) | Yes | Applied coupon code or NULL |
| `source` | VARCHAR(50) | Yes | Attribution source |
| `device` | VARCHAR(20) | Yes | Device used for purchase |
| `shipping_address_differs` | BOOLEAN | No | True = likely a gift purchase |

**Attribution Sources:** `google_search`, `google_shopping`, `meta_prospecting`, `meta_retargeting`, `email_campaign`, `email_flow`, `affiliate`, `direct`

**Coupon Codes:** `WELCOME10`, `SAVE15`, `HOLIDAY20`, `VDAY20`, `MOTHER25`, `BFCM30`

**Sample Data:**

| id | customer_id | date | product_name | total | source | coupon | gift? |
|:---|:------------|:-----|:-------------|:------|:-------|:-------|:------|
| 10001 | 4001 | 2026-02-10 | Photo Blanket 50x60 | $47.99 | email_campaign | VDAY20 | Yes |
| 10002 | 4002 | 2026-03-15 | Softcover Photo Book | $29.99 | google_search | -- | No |
| 10003 | 4003 | 2026-03-12 | Canvas Print 16x20 (x2) | $79.98 | direct | -- | No |

**Seeded:** ~1,200 orders (varies based on customer segment distribution)

---

### 6. `products`

Product catalog. Also loaded into ChromaDB for vector-based semantic search (RAG).

| Column | Type | Nullable | Description |
|:-------|:-----|:---------|:------------|
| `id` | INTEGER | PK | Product identifier |
| `name` | VARCHAR(255) | No | Product name |
| `category` | VARCHAR(100) | No | Product category |
| `base_price` | NUMERIC(10,2) | No | Retail price ($) |
| `avg_margin` | FLOAT | No | Average profit margin (0-1) |
| `bestseller_rank` | INTEGER | Yes | Sales rank (lower = better) |
| `seasonal_peak` | VARCHAR(100) | Yes | Peak selling season |
| `description` | TEXT | Yes | Product description |

**Categories:** `photo_books`, `blankets`, `wall_art`, `mugs`, `cards`, `calendars`, `gifts`

**Sample Data:**

| id | name | category | price | margin | rank | peak |
|:---|:-----|:---------|:------|:-------|:-----|:-----|
| 1 | Hardcover Photo Book 8x8 | photo_books | $39.99 | 65% | #1 | Christmas |
| 6 | Photo Blanket 50x60 | blankets | $59.99 | 70% | #3 | Mother's Day |
| 10 | Canvas Print 16x20 | wall_art | $39.99 | 72% | #5 | Valentine's |
| 15 | Classic Photo Mug 11oz | mugs | $14.99 | 60% | #2 | Christmas |

**Seeded:** 30 products

---

### 7. `customer_events`

Behavioral tracking events (equivalent to GA4 events). Records every interaction on the site.

| Column | Type | Nullable | Description |
|:-------|:-----|:---------|:------------|
| `id` | INTEGER | PK (auto) | Event identifier |
| `customer_id` | INTEGER | No | References `customers.id` |
| `session_id` | VARCHAR(50) | No | Session identifier (UUID prefix) |
| `timestamp` | DATETIME | No | Event timestamp |
| `event_type` | VARCHAR(50) | No | Event type (see below) |
| `page` | VARCHAR(255) | Yes | Page URL path |
| `product_id` | INTEGER | Yes | Product ID if on product page |
| `device` | VARCHAR(20) | Yes | Device type |
| `source` | VARCHAR(50) | Yes | Traffic source |

**Event Types:** `page_view`, `product_view`, `add_to_cart`, `begin_checkout`, `purchase`

**Sample Purchase Funnel (Customer 4001):**

| timestamp | event_type | page |
|:----------|:-----------|:-----|
| 14:22:01 | page_view | / |
| 14:22:45 | page_view | /category/photo |
| 14:23:12 | product_view | /product/6 |
| 14:23:30 | add_to_cart | /product/6 |
| 14:24:00 | begin_checkout | /checkout |
| 14:25:01 | purchase | /order-confirmation |

**Seeded:** ~3,600 events (completed funnels + abandoned sessions at 2x the order count)

---

### 8. `channel_daily_summary`

High-level daily rollup by marketing channel. Aggregated from `daily_campaign_metrics`. The first table the Budget Agent queries.

| Column | Type | Nullable | Description |
|:-------|:-----|:---------|:------------|
| `id` | INTEGER | PK (auto) | Row identifier |
| `date` | DATE | No | Summary date |
| `channel` | VARCHAR(50) | No | `google`, `meta`, `email`, `affiliate`, `direct` |
| `total_spend` | NUMERIC(10,2) | No | Total spend across all campaigns in channel |
| `total_revenue` | NUMERIC(10,2) | No | Total revenue across all campaigns |
| `orders` | INTEGER | No | Total orders (conversions) |
| `new_customers` | INTEGER | No | New customer acquisitions |
| `returning_customers` | INTEGER | No | Returning customer orders |
| `roas` | FLOAT | No | Channel-level ROAS |
| `blended_cpa` | NUMERIC(10,2) | No | Blended cost per acquisition |
| `aov` | NUMERIC(10,2) | No | Average order value |

**Sample Data (2026-03-15):**

| date | channel | spend | revenue | orders | roas | cpa | aov |
|:-----|:--------|:------|:--------|:-------|:-----|:----|:----|
| 2026-03-15 | google | $1,700 | $7,110 | 138 | 4.18x | $12.32 | $51.52 |
| 2026-03-15 | meta | $2,600 | $8,165 | 151 | 3.14x | $17.22 | $54.07 |
| 2026-03-15 | email | $0 | $3,355 | 57 | INF | $0 | $58.86 |
| 2026-03-15 | affiliate | $480 | $1,920 | 32 | 4.00x | $15.00 | $60.00 |
| 2026-03-15 | direct | $0 | $2,800 | 45 | INF | $0 | $62.22 |

**Seeded:** ~1,830 rows (5 channels x 366 days)

---

## Data Seeding Strategy

The seeding script (`backend/app/seed/seed_all.py`) generates a realistic B2C eCommerce dataset with the following characteristics:

**Execution:**
```bash
source venv/bin/activate
python -m backend.app.seed.seed_all
```

**Seeding Order:**
1. Drop and recreate all tables
2. Seed 30 products (static catalog)
3. Seed 20 campaigns (5 platforms)
4. Seed 18 ad creatives (across 6 campaigns)
5. Seed 500 customers (5 segments)
6. Seed ~1,200 orders (linked to customers and products)
7. Seed ~7,300 daily campaign metrics + ~1,830 channel summaries
8. Seed ~3,600 customer events (purchase funnels + abandoned sessions)
9. Load 30 products into ChromaDB vector store

**Realistic Patterns Built In:**

| Pattern | Implementation |
|:--------|:---------------|
| Seasonal spikes | Monthly multipliers: Dec=5.0x, Nov=3.5x, May=3.0x, Feb=2.5x |
| Weekend dip | Saturday/Sunday metrics at 0.9x weekday |
| Daily noise | Random 0.85-1.15 multiplier per day |
| Meta CPA anomaly | Campaign ID 6 has 1.8x CPA spike in last 7 days (for demo) |
| Gift detection | Gift buyers have `shipping_address_differs = True` 70% of the time |
| Coupon distribution | ~46% of orders have no coupon; rest use WELCOME10 through BFCM30 |
| Device distribution | 60% mobile, 30% desktop, 10% tablet |
| Geo distribution | 70% US, 20% UK, 10% CA |
| Abandoned sessions | 2x the number of completed orders (40% exit at page_view, 30% at product_view, 20% at cart, 10% at checkout) |

**Random Seed:** `random.seed(42)` for reproducible data generation.

---

## API Source Mapping

In a production system, each table maps to a real marketing API data source:

| Table | Primary API Source | Secondary Sources |
|:------|:-------------------|:------------------|
| `campaigns` | Google Ads API, Meta Ads API | Klaviyo API, ShareASale API |
| `daily_campaign_metrics` | Google Ads API (reports), Meta Ads API (insights) | GA4 Data API |
| `ad_creatives` | Google Ads API (ad_group_ads), Meta Ads API (adcreatives) | -- |
| `customers` | Shopify Customers API | Klaviyo Profiles API, GA4 |
| `orders` | Shopify Orders API | GA4 ecommerce events |
| `products` | Shopify Products API | Internal catalog system |
| `customer_events` | GA4 Data API (events) | Segment CDP |
| `channel_daily_summary` | Aggregated from `daily_campaign_metrics` | Custom ETL pipeline |

**Data Refresh Cadence (Production):**

| Frequency | Tables |
|:----------|:-------|
| Real-time / hourly | `customer_events`, `daily_campaign_metrics` |
| Daily | `channel_daily_summary`, `orders`, `customers` |
| On change | `campaigns`, `ad_creatives`, `products` |

---

## Data Volume Statistics

| Table | Seeded Rows | Production Estimate (12 months) |
|:------|:------------|:-------------------------------|
| `campaigns` | 20 | 50-100 |
| `daily_campaign_metrics` | ~7,300 | ~18,000+ |
| `ad_creatives` | 18 | 200+ |
| `customers` | 500 | 10,000+ |
| `orders` | ~1,200 | 50,000+ |
| `products` | 30 | 200+ |
| `customer_events` | ~3,600 | 200,000+ |
| `channel_daily_summary` | ~1,830 | ~1,830 |
| **Total** | **~14,500** | **~280,000+** |

---

## Related Documentation

- [Architecture](./architecture.md) -- System architecture with ERD overview
- [API Reference](./api-reference.md) -- Endpoints that query this data
- [AI Agents](./agents.md) -- How each agent uses the data
- [Demo Guide](./demo-guide.md) -- Walkthrough using the seeded data
