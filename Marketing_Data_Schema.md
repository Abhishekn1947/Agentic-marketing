# Marketing Data Schema — B2C eCommerce

## Data Sources

A B2C eCommerce marketing team pulls data from six systems, all feeding into a central data layer that AI agents query:

- **Google Ads API** — Search, Shopping, Display campaign performance
- **Meta Ads API** — Facebook/Instagram prospecting, retargeting
- **Klaviyo / Email Platform** — Automated flows, campaign sends, engagement
- **Affiliate Network (e.g. ShareASale)** — Partner-driven conversions
- **Google Analytics (GA4)** — On-site behavior, funnel events, attribution
- **Shopify / Internal Order System** — Transactions, customers, products

---

## Table 1: `campaigns`

*What marketing is currently running across all channels.*

**Columns:** `id`, `platform`, `campaign_name`, `type`, `status`, `daily_budget`, `start_date`, `end_date`, `target_audience`

**Sample rows:**

| id | platform | campaign_name | type | daily_budget |
|:---|:---------|:--------------|:-----|:-------------|
| 1 | google | US_Search_PhotoBooks_Brand | search | $500 |
| 2 | google | US_Shopping_AllProducts | shopping | $1,200 |
| 3 | meta | US_Prospecting_Blankets | prospecting | $800 |
| 4 | meta | US_Retargeting_CartAbandoners | retarget | $300 |
| 5 | meta | UK_Mothers_Day_Push | seasonal | $1,500 |
| 6 | email | Welcome_Series_Flow | automation | $0 |
| 7 | email | Abandoned_Cart_Recovery | automation | $0 |
| 8 | affiliate | ShareASale_US_General | affiliate | $0 |

**Additional fields per row:**

- **Target audience examples:** `brand_searchers`, `lookalike_purchasers_1pct`, `cart_abandon_7d`, `women_25_54_uk`, `new_subscribers`
- **Status:** `active`, `paused`, `ended`
- **End date:** NULL for evergreen campaigns, set for seasonal pushes

---

## Table 2: `daily_campaign_metrics`

*The core analytics table. One row per campaign per day. This is what the Budget Agent and Campaign Health Agent query constantly.*

**Columns:** `date`, `campaign_id`, `impressions`, `clicks`, `ctr`, `cpc`, `spend`, `conversions`, `revenue`, `roas`, `cpa`, `aov`, `cart_adds`, `checkout_starts`

**Sample data (2026-03-15):**

| Campaign | Spend | Revenue | ROAS | CPA | Conversions |
|:---------|:------|:--------|:-----|:----|:------------|
| Google Search (Brand) | $500 | $2,310 | 4.62x | $11.90 | 42 |
| Google Shopping | $1,200 | $4,800 | 4.00x | $12.50 | 96 |
| Meta Prospecting | $800 | $1,400 | **1.75x** | $28.57 | 28 |
| Meta Retargeting | $300 | $2,475 | **8.25x** | $6.67 | 45 |
| Meta Mothers Day | $1,500 | $4,290 | 2.86x | $19.23 | 78 |
| Email Welcome Flow | $0 | $1,925 | INF | $0 | 35 |
| Email Cart Recovery | $0 | $1,430 | INF | $0 | 22 |
| Affiliate | $480 | $1,920 | 4.00x | $15.00 | 32 |

**Key observations an AI agent would flag:**

- Meta Prospecting has ROAS 1.75x — below breakeven, losing money
- Meta Retargeting has ROAS 8.25x — gold mine, should scale budget
- Email campaigns cost nothing but drive $3,355/day — highest ROI channel
- Google Search (Brand) is efficient but small — room to increase budget

---

## Table 3: `ad_creatives`

*Individual ads within campaigns. Used by the Creative Testing Agent to detect fatigue and pick winners.*

**Columns:** `id`, `campaign_id`, `creative_name`, `format`, `headline`, `image_url`, `status`, `created_date`

**Sample creatives:**

| id | Campaign | Creative Name | Format | Headline |
|:---|:---------|:--------------|:-------|:---------|
| 101 | Google Search | brand_search_v3 | text | Printerpix Photo Books - 40% Off |
| 102 | Meta Prospecting | blanket_lifestyle_A | image | Wrap Up In Memories |
| 103 | Meta Prospecting | blanket_lifestyle_B | image | The Perfect Gift |
| 104 | Meta Prospecting | blanket_ugc_video | video | See What Customers Are Saying |
| 105 | Meta Mothers Day | mothers_day_emotional | video | For The Woman Who Gave You Everything |

**Creative performance (2026-03-15):**

| Creative | Impressions | Clicks | CTR | Conversions | Spend | Revenue |
|:---------|:-----------|:-------|:----|:------------|:------|:--------|
| blanket_lifestyle_A | 40,000 | 600 | 1.50% | 8 | $380 | $400 |
| blanket_lifestyle_B | 35,000 | 900 | **2.57%** | 16 | $340 | $800 |
| blanket_ugc_video | 10,000 | 200 | 2.00% | 4 | $80 | $200 |

**AI agent insight:** Creative A is fatigued (CTR 1.5%, ROAS ~1.0x). Creative B is the clear winner (2x the conversions, half the CPA). Agent recommendation: pause A, scale B's budget.

---

## Table 4: `customers`

*Customer profiles built from order history and behavior.*

**Columns:** `id`, `email`, `first_order`, `last_order`, `total_orders`, `total_spent`, `aov`, `ltv`, `segment`, `preferred_channel`, `geo`, `device`

**Sample customers:**

**Customer 4521 — "Gift Buyer"**

- Email: sarah.j@email.com
- Orders: 3 (May 2025 — Feb 2026)
- Total spent: $165.00 | AOV: $55.00
- Segment: `gift_buyer`
- Preferred channel: email
- Geo: US | Device: mobile
- *Ships to different addresses — confirmed gift purchaser. Buys around holidays. High email engagement.*

**Customer 4522 — "New Single Buyer"**

- Email: mike.t@email.com
- Orders: 1 (Mar 2026)
- Total spent: $29.99 | AOV: $29.99
- Segment: `new_single`
- Preferred channel: google_search
- Geo: US | Device: desktop
- *First-time buyer, low AOV. Needs nurture sequence to drive repeat purchase.*

**Customer 4523 — "Loyal Repeater"**

- Email: emma.w@email.com
- Orders: 8 (Feb 2025 — Mar 2026)
- Total spent: $520.00 | AOV: $65.00
- Segment: `loyal_repeater`
- Preferred channel: direct
- Geo: UK | Device: mobile
- *High LTV, comes back on her own. VIP candidate. Cross-sell opportunity.*

**Customer 4524 — "Holiday One-Timer"**

- Email: james.k@email.com
- Orders: 1 (Dec 2025)
- Total spent: $45.00 | AOV: $45.00
- Segment: `holiday_one_time`
- Preferred channel: meta_ad
- Geo: US | Device: mobile
- *Bought once at Christmas, never returned. Win-back campaign candidate.*

---

## Table 5: `orders`

*Transaction-level data. Every purchase.*

**Columns:** `id`, `customer_id`, `date`, `product_id`, `product_name`, `quantity`, `unit_price`, `total`, `coupon_code`, `source`, `device`, `shipping_address_differs`

**Sample orders:**

| Order | Customer | Product | Total | Source | Coupon | Gift? |
|:------|:---------|:--------|:------|:-------|:-------|:------|
| 10001 | 4521 | Photo Blanket 50x60 | $59.99 | email_campaign | VDAY20 | Yes |
| 10002 | 4522 | Softcover Photo Book | $29.99 | google_search | — | No |
| 10003 | 4523 | Canvas Print 16x20 (x2) | $79.98 | direct | — | No |
| 10004 | 4521 | Custom Mug Set (x3) | $44.97 | email_campaign | HOLIDAY15 | Yes |

**Key fields for AI agents:**

- **`source`** — Which marketing channel drove the sale (attribution)
- **`shipping_address_differs`** — Signals gift purchase (critical for Printerpix's personalization engine)
- **`coupon_code`** — Tracks promotion effectiveness and margin impact

---

## Table 6: `products`

*The product catalog. Also loaded into ChromaDB vector store for RAG-based recommendations.*

**Columns:** `id`, `name`, `category`, `base_price`, `avg_margin`, `bestseller_rank`, `seasonal_peak`, `description`

| Product | Category | Price | Margin | Bestseller | Peak Season |
|:--------|:---------|:------|:-------|:-----------|:------------|
| Hardcover Photo Book | photo_books | $39.99 | 65% | #1 | Christmas |
| Photo Blanket 50x60 | blankets | $59.99 | 70% | #3 | Mother's Day |
| Canvas Print 16x20 | wall_art | $39.99 | 72% | #5 | Valentine's |
| Custom Mug Set | mugs | $14.99 | 60% | #8 | Christmas |

**AI agent use:** The Customer Intelligence Agent uses RAG over this catalog to match product recommendations to customer profiles. Example: "Customer 4521 is a gift buyer approaching Father's Day — recommend canvas prints and mugs based on past blanket/mug purchases."

---

## Table 7: `customer_events`

*Behavioral tracking — equivalent to GA4 events. Records every interaction on the site.*

**Columns:** `id`, `customer_id`, `session_id`, `timestamp`, `event_type`, `page`, `product_id`, `device`, `source`

**Example: Successful purchase funnel (Customer 4521)**

| Time | Event | Page |
|:-----|:------|:-----|
| 14:22:01 | page_view | /blankets |
| 14:22:45 | product_view | /product/photo-blanket |
| 14:23:12 | add_to_cart | /product/photo-blanket |
| 14:23:30 | begin_checkout | /checkout |
| 14:25:01 | purchase | /order-confirmation |

*Clean funnel: browse → view → cart → checkout → buy in under 3 minutes.*

**Example: Bounced session (Customer 4524)**

| Time | Event | Page |
|:-----|:------|:-----|
| 15:10:00 | page_view | / (homepage) |
| 15:10:22 | page_view | /mugs |
| 15:11:05 | product_view | /product/custom-mug |
| 15:11:30 | bounce | /product/custom-mug |

*Viewed a product and left. The Funnel Agent flags this for retargeting — "Customer viewed mugs from Meta ad, did not add to cart. Trigger retargeting ad with 10% discount."*

---

## Table 8: `channel_daily_summary`

*High-level daily rollup by marketing channel. The first thing the Budget Agent looks at.*

**Columns:** `date`, `channel`, `total_spend`, `total_revenue`, `orders`, `new_customers`, `returning_customers`, `roas`, `blended_cpa`, `aov`

**Sample (2026-03-15):**

| Channel | Spend | Revenue | Orders | New | Returning | ROAS | CPA | AOV |
|:--------|:------|:--------|:-------|:----|:----------|:-----|:----|:----|
| Google | $1,700 | $7,110 | 138 | 95 | 43 | 4.18x | $12.32 | $51.52 |
| Meta | $2,600 | $8,165 | 151 | 112 | 39 | 3.14x | $17.22 | $54.07 |
| Email | $0 | $3,355 | 57 | 0 | 57 | INF | $0 | $58.86 |
| Affiliate | $480 | $1,920 | 32 | 28 | 4 | 4.00x | $15.00 | $60.00 |
| Direct | $0 | $2,800 | 45 | 8 | 37 | INF | $0 | $62.22 |

**At a glance:**

- Google is most efficient paid channel (4.18x ROAS)
- Meta spends the most ($2,600) but ROAS is mediocre (3.14x) — needs optimization
- Email drives $3,355/day at zero cost — highest ROI, all returning customers
- Affiliate is solid (4.00x ROAS) and drives mostly new customers (28 of 32)
- Direct has highest AOV ($62.22) — loyal customers buy more

---

## How Each Agent Uses This Data

**Budget Optimization Agent**

- Queries: `channel_daily_summary`, `daily_campaign_metrics`
- Analyzes: ROAS trends by channel, marginal return curves, spend vs. revenue
- Action: Reallocates budget from underperforming to high-performing campaigns

**Campaign Health Agent**

- Queries: `daily_campaign_metrics`, `ad_creatives`
- Analyzes: Day-over-day CPA/CTR changes, creative fatigue detection
- Action: Pauses fatigued creatives, alerts on anomalies

**Customer Intelligence Agent**

- Queries: `customers`, `orders`, `customer_events`, `products` (via RAG)
- Analyzes: Purchase patterns, gift signals, segment behavior, product affinity
- Action: Generates personalized recommendations, triggers targeted campaigns

**Funnel Analysis Agent**

- Queries: `customer_events`, `daily_campaign_metrics`
- Analyzes: Drop-off by stage/device/source, conversion path analysis
- Action: Identifies friction points, recommends UX and targeting fixes

**Forecasting Agent**

- Queries: `daily_campaign_metrics`, `orders`, `channel_daily_summary`
- Analyzes: Historical seasonal patterns, YoY growth, demand modeling
- Action: Recommends budget and inventory plans for upcoming events
