# Product Website Visibility Score

Give every product a **0–100 website visibility score** shown as a colored
traffic-light indicator, so you can tell at a glance how findable and complete a
product is in the online catalog — and exactly what to fix to improve it.

## Overview
The module computes a weighted score on each Product (Product Template) from the
content that actually drives visibility and conversion on the website: SEO
metadata, images, descriptions, category, price and internal reference. The score
maps to a color level and comes with a per-criterion breakdown of what is missing.

Publishing status is intentionally **not** part of the score — a product can be
fully optimized yet unpublished, or published but poor. The Published/Unpublished
state is shown next to the indicator as separate information.

## Key Features

- Computed `website_visibility_score` (0–100) and `website_visibility_level` on
  product template, stored for filtering and grouping.
- Colored traffic-light indicator on the product form, plus a breakdown page
  listing every criterion, the points it is worth, and whether it is met.
- Product list columns (score bar + level badge, hidden by default, enable from
  the optional-columns menu).
- Search filters "Visibility: needs attention" and "Visibility: invisible",
  and group-by visibility level to triage the whole catalog.
- Configurable weights, names, order and active state for the eight built-in
  criteria — no code required (new criteria need code).

## How the score works
The score is the weighted sum of the met criteria, normalized to 0–100. Default
criteria and weights (total 100):

| Criterion | Field | Weight |
|---|---|---|
| SEO complete (title + description + keywords) | `is_seo_optimized` | 25 |
| Main image | `image_1920` | 18 |
| Website description (rich) | `website_description` | 15 |
| Public category | `public_categ_ids` | 12 |
| Image gallery (≥ 2 extra images besides the main one) | `product_template_image_ids` | 10 |
| eCommerce description (short) | `description_ecommerce` | 10 |
| Sale price set | `list_price` | 5 |
| Internal reference (SKU), on the product or on at least one active variant | `default_code` | 5 |

Levels: *Invisible* 0–39 (red), *Weak* 40–69 (orange), *Good* 70–89 (teal),
*Optimal* 90–100 (green), with the same colors on the form and in the list. The
interface is in English, with a Romanian translation.

The score recomputes automatically whenever a source field changes (stored
compute with dependencies — no scheduled job needed).

## Configuration
Criteria live under *Website → eCommerce → Products → Product
Visibility*, shown to Sales Administrators and Settings administrators; the Sales
app is not needed. Each criterion
has a fixed code (mapped to the check in code), a weight, a sequence and an active
flag. Only Settings administrators can change them: deactivate a criterion or
change its weight to fit your catalog.

After changing weights, select at least one criterion in the list and run
**Actions → Recompute Visibility Scores** (Settings administrators only). It re-evaluates all existing
products, archived ones included, whatever rows are selected; new edits recompute
on the fly.

## Usage
1. Open a Product. The colored indicator shows the score, level and publish state.
2. Open the **Website Visibility** tab to see the breakdown — red rows are what
   is dragging the score down, green chips are what is already in place.
3. In the product list, enable the visibility columns and/or apply the
   "needs attention" filter to find products that need work, or group by level.

## Scope & Limitations

- Score measures on-page content completeness for visibility; it does **not**
  measure actual traffic, ranking or sales.
- Availability/stock is deliberately excluded — it is not a visibility factor and
  varies legitimately per product.
- Criterion codes are fixed in code; weights and active state are configurable.

## License
OPL-1
