# Brief: deltatech_eudr

> Brief, 10.12.2026, decisions closed.

## Request

„Modul EUDR (Regulamentul UE 2023/1115, lemn și produse din lemn) pentru Odoo 20 [...]. Doar
brieful deocamdată.” (10.12.2026, after reading
https://avocatludusan.ro/regulamentul-eudr-obligatii-lemn-produse-din-lemn-30-decembrie-2026/)

## Purpose

From 30 December 2026, every company that places wood or wood products listed in Annex I of
Regulation (EU) 2023/1115 on the EU market, or exports them, has to prove that they are
deforestation-free and legal. For wood that was already under EUTR there is no postponement for
micro and small companies. Operators must collect origin data (species, country, harvest date,
geolocation), file a due diligence statement (DDS) in the EU information system (TRACES) and
pass the DDS reference number downstream. Downstream operators and traders must keep supplier,
customer and DDS references for 5 years.

Today Odoo has no place for any of this. With the module, the company marks the relevant
products, records origin and DDS references at receipt, carries them through stock and
production by lot, prints them on the delivery note and invoice, and keeps a 5-year register it
can show to the Forest Guard (Garda Forestieră) on request.

## Who operates

- Purchasing / warehouse (receipt): enters the supplier's DDS reference and verification
  number, and origin data when the company is the operator. Group `stock.group_stock_user`.
- EUDR responsible (compliance): maintains origins, statements, HS codes and settings, and runs
  the register. New group `EUDR Manager`, implied by `stock.group_stock_manager`.
- Sales / invoicing: no action; references are printed automatically.

## Scope

- Suite and technical name: `deltatech` / `deltatech_eudr`. Paid module.
- New module, not an extension: no module covers EUDR (checked: wiki_module_odoo, suite READMEs,
  Odoo 20 community and enterprise). Closest precedent: `l10n_ro_cbam` (EU regulation, CN code
  driven).
- `depends`:
  - `stock`: lots, moves, the `consume_line_ids`/`produce_line_ids` traceability that also
    covers manufacturing without depending on `mrp`;
  - `purchase_stock`: DDS references entered on the receipt coming from a purchase order;
  - `sale_stock`: references printed on the delivery of a sale order;
  - `account`: references printed on the customer invoice.
- New models:
  - `eudr.hs.code`: Annex I headings (code prefix, description, commodity, supplementary unit
    of the Combined Nomenclature — m³ for 4403, 4406, 4407, 4408, 4412 —, exclusion notes:
    used/second-hand, waste, packaging, samples). Seeded for wood after Delegated Reg. (EU)
    2026/2102: ex 4401–4421, ex 47, ex 48, ex 9401 (31 00, 41 00, 61 00, 69 00, 80 00, 91 90),
    ex 9403 30/40/50/60/91, ex 9406 10 00. Chapter 49 is not included (removed by 2025/2650).
  - `eudr.production.place`: plot of land: producer, country, name/reference (e.g. SUMAL APV,
    forest unit), area (ha), geometry as GeoJSON (WGS84, Point/MultiPoint/Polygon/MultiPolygon,
    6 decimals recommended), harvest date or period.
  - `eudr.statement`: a DDS or simplified declaration (SD): type (DDS/SD), reference number
    (max 14), verification number (5–35), origin (received from supplier / filed by us),
    activity (import/export/domestic), supplier, HS code, species, net mass (kg), quantity in
    the supplementary unit (m³ for sawn wood), production places, last
    verification result and date, company.
- Standard models extended:
  - `product.template`: `eudr_relevant`, `eudr_hs_code_id`, `eudr_species_common`,
    `eudr_species_scientific`, `eudr_used_exempt` (second-hand / packaging exclusion).
  - `stock.lot`: `eudr_statement_ids`, `eudr_production_place_ids` (inherited from consumed
    lots on production).
  - `stock.picking`: `eudr_statement_ids` (entered on the receipt), `eudr_lot_statement_ids` (computed from the lots), EUDR status.
  - `account.move`: `eudr_statement_ids` (computed from the delivered lots).
  - `res.company`: EUDR role defaults (operator / downstream / trader), SME flag, EORI,
    missing-data policy (block / warn), TRACES environment (acceptance / production), TRACES
    username and authentication key (40 characters, valid 2 years, expiry date shown).

## Flow

1. The EUDR manager installs the module; the Annex I wood headings are loaded.
2. On the product form, EUDR tab: tick *EUDR relevant*, choose the HS heading, species. Lot
   tracking is required for relevant products.
3. Receipt from a supplier that is already an operator (downstream case): on the EUDR tab of the
   receipt the warehouse user enters the DDS reference and verification number from the supplier's
   delivery note.
4. Receipt where the company is the operator (import from outside the EU, own harvest, purchase
   from a primary producer without DDS): the user picks or creates the production place
   (GeoJSON pasted or uploaded), harvest date; validation creates a draft statement *to be
   filed by us*.
5. The EUDR manager files the DDS by hand in the TRACES web interface, then enters the returned reference and
   verification number on the draft statement, which becomes *filed*.
6. Manufacturing: finished lots inherit the statements and production places of the consumed
   lots.
7. Delivery to customer: the delivery note and the invoice show "EUDR DDS: <ref> / <verif>" for
   every statement on the delivered lots.
8. Register: menu Inventory → Reporting → EUDR register: one line per relevant move (date,
   product, HS, lot, quantity, supplier or customer with name/address/e-mail/website, DDS
   references), exportable to Excel, kept 5 years.

## Acceptance criteria

- **CA1:** After install, Inventory → Configuration → EUDR → HS headings lists the wood headings
  4401 … 4421, 47, 48, the six 9401 subheadings, 9403 30/40/50/60/91 and 9406 10 00, and no
  chapter 49.
- **CA2:** On a product with HS 4407 and *EUDR relevant* ticked, the EUDR tab shows HS code
  and species; saving a relevant product without lot tracking shows an error.
- **CA3:** Validating a receipt of a relevant product whose lot has no statement and no
  production place is blocked with a message naming the product and lot; with the setting
  *Warn only* the receipt validates and the picking shows a red "EUDR data missing" badge.
- **CA4:** A DDS reference longer than 14 characters or a verification number outside 5–35
  characters cannot be saved.
- **CA5:** A production place with GeoJSON of type LineString, an invalid JSON, or a Point
  without area while the area field is above 4 ha, is refused with an explicit message.
- **CA6:** A receipt from a supplier outside the EU creates, on validation, one draft statement
  per HS heading and species
  with activity *Import*, the supplier, HS code, species, net mass (quantity x product weight),
  volume in m³ for headings measured in m³ (converted from the unit of measure when it is a
  volume unit, otherwise quantity x product volume) and production places.
- **CA7:** In an MO that consumes lot L1 (DDS A) and lot L2 (DDS B), the finished lot shows
  both DDS A and B on its EUDR tab.
- **CA8:** The delivery slip PDF and the customer invoice PDF for a relevant lot show the line
  "EUDR DDS: <reference> / <verification>" for each statement; for non-relevant products
  nothing is printed.
- **CA9:** The EUDR register shows, for a given period, receipts and deliveries of relevant
  products with quantity, volume in m³, partner name, address, e-mail, website and DDS
  references, and exports to XLSX.
- **CA10:** Deleting a statement linked to a validated move is refused; archiving is allowed.
- **CA11:** "Verify in TRACES" on a statement stores the result
  (usable / not usable / not found) and the check date; a *not found* result shows a red badge
  on the statement and on the receipts that use it.
- **CA12:** "Verify in TRACES" without TRACES credentials on the company shows a message
  pointing to the settings; a wrong key shows the TRACES authentication error, not a traceback.

## Edge cases

- Multi-company: statements, production places and settings are per company; HS codes shared.
- Return to supplier / from customer: references follow the lot; the register shows the return
  as a separate line.
- Cancelled picking: no draft statement is created; a draft already created is removed if not
  filed.
- Second-hand or packaging products: `eudr_used_exempt` removes them from all checks.
- Product with HS heading not in Annex I: *EUDR relevant* can be ticked only with an Annex I
  heading.
- Insufficient rights: a stock user can enter references on receipt but cannot edit filed
  statements or production places.
- Operator receipt without production place: blocked (or warned, per setting). Checking the species and the geolocation itself is left for a next version.

## Decisions taken

| Decision | Choice | Reason |
|---|---|---|
| Commodities | Data model generic (commodity on HS code), data seeded only for wood | Wood is the request; other commodities are only data later. *Presumed* |
| HS codes | Own `eudr.hs.code` table, not `account_intrastat` | `account_intrastat` is Enterprise; Annex I headings carry exclusions Intrastat codes don't |
| Manufacturing | Propagation via `stock.move.line` consume/produce links, no `mrp` dependency | The links live in `stock` |
| Printing DDS | On delivery slip and invoice PDF | Art. 4(7) requires passing the numbers downstream; cheapest visible channel |
| GeoJSON | Stored as text, validated server-side; no map widget | Map display is a nice-to-have; validation is what TRACES refuses |
| SUMAL | Free text reference on the production place (APV / aviz) | No official SUMAL–EUDR integration exists today |
| Missing data | Setting *Block / Warn only*, default *Block* | Lets a company go live on 30.12 while data is completed. *Presumed* |
| Quantity | Net mass (kg) and quantity in the CN supplementary unit (m³ for 4403, 4406, 4407, 4408, 4412) on the statement; volume in m³ in the register | TRACES `goodsMeasure` carries both; asked by the user on 10.12.2026 |
| Versions | 20.0 and 19.0 (same code; on 19.0 `ir.model.access` + `ir.rule`, `product_uom_id` on move lines, Font Awesome icon) | 19.0 asked by the user on 10.12.2026 |
| Retention | No deletion of statements linked to moves; archive only | 5-year retention obligation |
| Suite | `deltatech`, EN, Community | EU-wide obligation; Apps Store market beyond Romania. Answered 10.12.2026 |
| Price | Paid, 300 EUR | Between the bitshop grid (180) and the regulatory tier of l10n_ro_ent (500); deltatech has no pricing config. Answered 10.12.2026 |
| TRACES API | v1 only `verifyDeclaration` (SOAP built with `requests`, no `zeep`); `submitDds` in a later `deltatech_eudr_traces` | Small and useful for downstream before 30.12; no external dependency. Answered 10.12.2026 |
| Traceability | Lot tracking required for relevant products | Exact link, works through manufacturing. Answered 10.12.2026 |

## Open decisions

None.

## Out of scope

- DDS filing through the API (`submitDds`, amend, withdraw): module `deltatech_eudr_traces`.
- Non-wood commodities (cattle, cocoa, coffee, palm oil, rubber, soy) data and their specific
  rules.
- SUMAL integration (import of APV, Stereo 70 → WGS84 conversion): possible later module.
- e-Factura UBL: the DDS numbers are not written into the XML in v1.
- Risk assessment and mitigation workflow (art. 10–11) beyond the simplified regime for
  low-risk countries; risk documents may be attached to the statement as files.
- Map widget for production places.
- Simplified declaration filing for micro/small primary operators (art. 4a).
- Customer portal display of DDS references.

## Sources

- Reg. (EU) 2023/1115, consolidated 18.09.2026: https://eur-lex.europa.eu/eli/reg/2023/1115/2026-09-18
- Reg. (EU) 2025/2650: https://eur-lex.europa.eu/eli/reg/2025/2650/oj/eng
- Delegated Reg. (EU) 2026/2102, Annex I text: https://data.consilium.europa.eu/doc/document/ST-11910-2026-ADD-1/en/pdf
- TRACES EUDR documentation: https://eudr.webcloud.ec.europa.eu/tracesnt/help/eudr-documentation/operator/index.html
- GeoJSON rules: https://eudr.webcloud.ec.europa.eu/tracesnt/help/eudr-documentation/operator/geojson-description.html
- Romania: HG 1.029/2024; GFN draft control order (27.11.2026): https://gfn.gov.ro/2026/11/29/proiect-de-ordin-privind-aprobarea-metodologiei-de-exercitare-a-atributiilor-de-control-prevazute-la-art-3-lit-b-din-hotararea-guvernului-nr-1-029-2024-pentru-stabilirea-unor-masuri-de-punere-in-a/
