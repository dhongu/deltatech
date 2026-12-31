Support for the **EU Deforestation Regulation (EUDR)**, Regulation (EU) 2023/1115 as amended by
Regulation (EU) 2025/2650, for wood and wood products. The obligations apply from 30 December
2026; for wood already covered by EUTR there is no postponement for micro and small companies.

The module keeps, for every lot of a relevant product, the due diligence statements (DDS) that
cover it and the production places (geolocation) it comes from, and passes the DDS reference
and verification numbers downstream:

- **Annex I headings** for wood (ex 4401–4421, ex 47, ex 48, the wooden seats of ex 9401,
  ex 9403, ex 9406 10 00), with the exclusions of Delegated Regulation (EU) 2026/2102;
- **EUDR tab on the product**: relevant flag, heading, species (common and scientific name),
  exclusion for used goods and packaging; relevant products must be tracked by lots;
- **Receipts**: the supplier's DDS reference and verification number are entered on the
  receipt and attached to the received lots; when the company is the operator (import, own
  harvest), production places are entered instead and a draft statement is created on
  validation, ready to be filed in TRACES, with the net mass and, for the headings measured in
  m³ (4403, 4406, 4407, 4408, 4412), the volume taken from the unit of measure or the product
  volume;
- **Missing data check**: a receipt of a relevant product without statement or production
  place is blocked, or only flagged, depending on the company setting;
- **Production places** with GeoJSON validated against the rules of the EU information system
  (Point, MultiPoint, Polygon, MultiPolygon, no holes, polygon required above 4 ha);
- **Manufacturing**: a produced lot inherits the statements and places of the consumed lots;
- **Downstream communication**: "EUDR DDS: reference / verification" printed on the delivery
  slip and on the customer invoice;
- **EUDR register**: receipts and deliveries of relevant products with quantity, volume in m³,
  partner name, address,
  e-mail, website and DDS references, exportable to Excel, for the 5-year retention period;
- **TRACES verification**: checks a reference and verification number pair with the
  `verifyDeclaration` web service (acceptance or production environment).

Filing a DDS through the TRACES API is not part of this module.
