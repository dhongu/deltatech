**Settings**

In *Inventory > Configuration > Settings*, section *EUDR (Deforestation Regulation)*, choose
the default role of the company, what happens to a receipt without EUDR data (*Block
validation* or *Warn only*) and, as administrator, the TRACES web service credentials.

![Inventory settings, EUDR section: default role, SME, EORI, missing data policy set to Block validation and the TRACES web service block](static/description/en/01_setari_eudr.png)

The Annex I wood headings are loaded on install, in *Inventory > Configuration > EUDR > HS
headings*, each with its exclusion note and, for the headings measured in volume, the m³ supplementary unit.

![EUDR HS headings list: code, description, commodity Wood and exclusion note, first rows of the 35, with the m³ supplementary unit on 4403, 4406, 4407, 4408 and 4412](static/description/en/02_pozitii_hs_anexa_i.png)

On every wood product in scope, open the *EUDR* tab: tick *EUDR relevant*, choose the heading
and fill in the species. The product must be tracked by lots.

![Oak lumber product form, EUDR tab: EUDR relevant ticked, heading 4407, species Oak and Quercus robur](static/description/en/03_produs_tab_eudr.png)

**Buying from an operator**

On the receipt, *EUDR* tab, under *Supplier is the operator*, click *Add a line*: pick the
supplier's statement if it already exists (one DDS can cover several deliveries), or click
*Create New* and enter the reference number and the verification number printed on the
supplier's delivery note. Then validate. The statement is
attached to the received lots.

![Receipt of oak lumber, EUDR tab: the supplier's reference and verification numbers, the receipt is done and the lot carries the statement](static/description/en/04_receptie_dds_furnizor.png)

The lot shows its statements and production places in the *EUDR* group.

![Lot form with the EUDR group listing the statement received from the supplier](static/description/en/05_lot_declaratii.png)

A receipt without statement or production place is blocked; with *Warn only* it is validated
and flagged *EUDR data missing*.

![Receipt validated with Warn only: red EUDR data missing badge next to the title](static/description/en/06_receptie_date_lipsa.png)

**Being the operator (import, own harvest)**

Create the production place in *Inventory > Configuration > EUDR > Production places*: country,
area, harvest period and the GeoJSON geolocation (WGS84, longitude first; a plot above 4 ha must
be a polygon).

![Production place form: country Ukraine, area in hectares, harvest period and the GeoJSON polygon in the Geolocation tab](static/description/en/07_loc_productie_geojson.png)

On the receipt, *EUDR* tab, choose the production places under *We are the operator* and
validate.

![Receipt from the Ukrainian supplier, EUDR tab with the production place and the statement created on validation](static/description/en/08_receptie_operator_locuri.png)

One statement *To be filed* is created per HS heading and species, with activity *Import*, supplier, heading, species, net mass,
volume in m³ (for sawn wood and the other headings measured in m³) and production places. File it in TRACES, enter the returned numbers and click *Mark as filed*.

![EUDR statement To be filed: source Filed by us, activity Import, supplier, heading 4407, species, net mass and production place](static/description/en/09_declaratie_de_depus.png)

**Manufacturing and selling**

A lot produced from relevant lots inherits all their statements.

![Oak table lot: EUDR group with the two statements inherited from the consumed lumber lots](static/description/en/10_lot_produs_finit.png)

The delivery slip and the customer invoice print "EUDR DDS: reference / verification" for every
statement of the delivered lots.

![Delivery slip of the oak table with the EUDR DDS line under the product table](static/description/en/11_aviz_dds.png)

![Customer invoice of the oak table with the EUDR DDS line above the invoice notes](static/description/en/12_factura_dds.png)

**Register**

*Inventory > Reporting > EUDR register* lists receipts and deliveries of relevant products with
partner name, address, e-mail, website and DDS references. Filter the period and use *Export* to
obtain the Excel file for the competent authority.

![EUDR register: the receipt from the supplier and the delivery to the customer, with partner, address, e-mail, volume in m³ and EUDR statements; the receipt validated with a warning has none](static/description/en/13_registru_eudr.png)

**Checking a statement in TRACES**

On a statement with both numbers, click *Verify in TRACES*. The result (usable, not usable, not
found), the TRACES status and the check date are stored; receipts using a statement that is not
usable get the red *TRACES problem* badge and status.

![Statement checked in TRACES: result Usable, status AVAILABLE and check date in the TRACES check group](static/description/en/14_declaratie_verificata_traces.png)
