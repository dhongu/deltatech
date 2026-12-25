## 20.0.1.0.7 (2026-12-25)

- Fix: the price fetch now connects to the exact IP address that passed the public-address check; the host name is not resolved a second time. Each redirect is checked in the same way. The proxy settings of the server environment are not used for these requests.

## 20.0.1.0.6 (2026-12-14)

- JSON-LD prices are now found when the product type is written as the full schema.org IRI (`https://schema.org/Product`, `schema:Product`) or as a list of types; the same applies to `AggregateOffer`. Types from other namespaces are still ignored.

## 20.0.1.0.5 (2026-12-14)

- Fix: a page that states its price only in HTML metadata (Open Graph `product:price:currency`,
  schema.org `itemprop="priceCurrency"`) was saved in the line's previous currency (e.g. 19.99 EUR
  stored as 19.99 RON) and reported OK. The currency is now read together with the amount.
- A currency stated by the page that does not exist in Odoo (not even archived) now fails the fetch
  with "Unknown currency on page: …"; the previous price and currency are kept.

## 20.0.1.0.4 (2026-11-03)

- Description rewritten from the code: removed the product-level button that fetches all lines, which does not exist; prices are fetched line by line.
- Documented that Auto Fetch is only a marker (no scheduled fetch) and the public-address check on URLs.
- Banner: "On-demand price fetch (per line or all)" corrected to per line.

## 20.0.1.0.3 (2026-10-22)

- Listed on Odoo Apps as *Competitors Price Tracker* (was *Competitors Price*). The technical name `deltatech_competitors_price` does not change.

## 20.0.1.0.2 (2026-10-16)

- Migration to 20.0: access rights declared in `ir.access`; no other code change was needed.
- The SSRF tests mute the warnings logged for the rejected URLs (expected by design).

## 19.0.1.0.2 (2026-10-02)

- Security: "Fetch" sent the HTTP request to any product URL, so a user could make the
  server call internal services (127.0.0.1, private networks, cloud metadata). Only
  http(s) URLs whose host resolves exclusively to public addresses are fetched now;
  redirects are followed manually (at most 5) and every hop is checked the same way.
  A rejected URL is reported in the fetch status. **Behavior change:** competitor URLs
  on an intranet/private address are no longer fetched.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
