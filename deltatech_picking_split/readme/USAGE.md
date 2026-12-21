## Splitting a Transfer

1. Go to **Inventory > Operations > Transfers > Deliveries** (or any other transfer type) and open
   a transfer that is not yet **Done** or **Cancelled**.
2. Click the ⋮ button next to the transfer name (the **Action** menu) and select **Manual Backorder**.

![Delivery in the Ready state with three lines, one partly available and one not available; the Action menu is open and Manual Backorder is highlighted, above the standard Split action](static/description/en/01_livrare_meniu_actiune.png)

3. The **Manual Backorder** window lists every line with its **Demand** and an editable **Kept**
   quantity. The proposed **Kept** quantity, in the unit of measure of the line, is the whole demand
   when free stock plus planned receipts cover it, otherwise the reserved quantity. On a delivery,
   check it: it may include goods not yet arrived. On a receipt, the lines are fully reserved, so
   the proposal is the whole demand.
4. Change **Kept** where needed: the full demand keeps the line in the transfer, 0 moves the whole
   line to the backorder, and a value in between splits the line.
5. Click **Apply**.

![Manual Backorder window: Product, Demand and Kept columns, with the proposals 10 → 6, 8 → 8 and 12 → 0; the Kept column and the Apply button are highlighted](static/description/en/02_fereastra_restanta_manuala.png)

The original transfer keeps only the kept quantities, still reserved, and stays **Ready**. A
message with a link to the new backorder is posted in the chatter.

![Original delivery after the split, Ready: the Demand column (highlighted) shows the kept quantities, still reserved; the chatter message links to the new backorder](static/description/en/03_livrare_dupa_impartire.png)

The backorder is a copy of the original transfer (partner, operation type, source document) with
**Back Order of** set to it. It holds the lines kept at 0 and the remaining part of the split
lines. The new part of a split line starts in **Draft**, unreserved: click **Mark as To Do** and,
on a delivery, **Reserve** when the goods are in stock. Lines moved whole keep their
state and reservation, so a backorder holding only such lines is **Ready** or **Waiting** at once.

![New backorder in Draft: Back Order of points to the original delivery; the Demand column (highlighted) shows the moved quantities, 12 and 4, both Not Available](static/description/en/04_restanta_noua.png)

## When the Split Is Refused

The window changes nothing and shows a message when every line keeps its whole demand, when every
line keeps nothing, when a kept quantity is below 0 or above the current demand of the line, when a
line no longer belongs to the transfer, or when the transfer is already done or cancelled. It
also refuses to split a line whose picked quantity is above the kept quantity: reduce the picked
quantity to at most the kept quantity first, then split.

![Invalid Operation dialog over the Manual Backorder window: Nothing to move: every line keeps its whole demand](static/description/en/05_impartire_refuzata.png)
