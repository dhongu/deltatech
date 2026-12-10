**Buying from an operator (downstream operator or trader)**

1. Open the receipt of a relevant product. On the *EUDR* tab, under *Supplier is the operator*,
   add a line with the reference number and verification number printed on the supplier's
   delivery note.
2. Enter the lot numbers and validate. The statement is attached to the received lots; open the
   lot to see it in the *EUDR* group.

**Being the operator (import, own harvest, purchase from a primary producer)**

1. Create the production places in *Inventory > Configuration > EUDR > Production places*:
   country, area, harvest period and the GeoJSON geolocation (WGS84, longitude first).
2. On the receipt, *EUDR* tab, choose the production places and validate. A draft statement is
   created with activity *Import* for suppliers outside the EU (*Domestic* otherwise), the
   heading, species, net mass and places.
3. File the statement in the TRACES web interface, then enter the returned reference and
   verification numbers on the draft statement and click *Mark as filed*.

**Selling**

The delivery slip and the customer invoice print one line "EUDR DDS: reference / verification"
for every statement of the delivered lots, including those inherited through manufacturing.

**Checking a reference in TRACES**

On a statement with reference and verification number, click *Verify in TRACES*. The result
(usable, not usable, not found) and the check date are stored; a statement that is not usable
or not found is shown in red, and the receipts that use it get the *TRACES problem* status.

**Register**

*Inventory > Reporting > EUDR register* lists the receipts and deliveries of relevant products
with partner data and DDS references. Filter by period and use *Export* to obtain an Excel file
for the Forest Guard or any other competent authority.
