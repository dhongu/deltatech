**Open the wizard**

Go to **Inventory → Operations → Adjustments → Transfer Product to Product**.

![Inventory Operations menu open, with Transfer Product to Product highlighted under Adjustments](static/description/en/01_meniu_transfer.png)

**Fill in and confirm**

- **From Product**: the product whose quantity leaves the stock;
- **Adjustment Location**: the stock location where the swap happens; it fills in **Operation Type**
  with the warehouse's **Internal Transfers** type (also when **Storage Locations** is off);
- **To Product**: the product that receives the quantity;
- **Quantity**: the same figure is removed from the first product and added to the second, each in
  its own unit of measure.

**Adjusting Location** is filled in with the inventory adjustment location of the source product.
A red banner warns when the two products have a different cost (green when it is the same); it
does not block. Click **Confirm**.

![Wizard filled in: From Product GV-OLD, Adjustment Location WH/Stock, To Product GV-NEW, Quantity 4.00, with the red cost warning and the Confirm button](static/description/en/02_asistent_completat.png)

**Check the two transfers**

Two internal transfers are created and validated: the source product goes from the stock location
to *Inventory adjustment*, the destination product from *Inventory adjustment* to the stock
location, for the quantity actually taken out.

![Transfers list with the two done internal transfers, in opposite directions](static/description/en/03_transferuri_efectuate.png)

The outgoing transfer shows the incoming one in **Replacement Transfer**, under **Source Document**.

![Outgoing transfer: WH/Stock to Inventory adjustment, Replacement Transfer set to the incoming transfer, GV-OLD 4.00](static/description/en/04_transfer_iesire.png)

![Incoming transfer: Inventory adjustment to WH/Stock, GV-NEW 4.00](static/description/en/05_transfer_intrare.png)

**Accounting**

The journal entries are those of the stock valuation for moves to and from the inventory
adjustment location. With the Romanian stock accounting (`l10n_ro_stock_account`), the outgoing
transfer books 607 / 371 at the cost of the source product and the incoming one reverses 607 / 371
(negative amounts) at the cost of the destination product, in the **Inventory Valuation** journal.
A cost difference therefore changes the stock value.
Confirm only with aligned costs: when the destination product has no stock yet, set its cost to the
cost of the source product first; when it already has stock, changing its cost revalues that stock,
so agree the treatment with your accountant. A real impairment is booked separately.

![Journal entry of the outgoing transfer: 607000 debit 200.00, 371000 credit 200.00](static/description/en/06_nota_iesire.png)

![Journal entry of the incoming transfer: 607000 debit -220.00, 371000 credit -220.00](static/description/en/07_nota_intrare.png)

**Source product only partly available**

The standard **Create Backorder?** dialog opens. **Create Backorder** validates both transfers for
the available quantity and keeps the rest in a backorder on each side; **No Backorder** validates
both for the available quantity only; **Discard** leaves both transfers open and linked:
validating the outgoing transfer later, from its form, also validates the incoming one for the same
quantity, and cancelling it also cancels the incoming one.

![Create Backorder? dialog with the Create Backorder and No Backorder buttons highlighted](static/description/en/08_confirmare_backorder.png)

**Limitations**

- The destination product cannot be tracked by lots or serial numbers.
- The quantity is not converted between units of measure.
