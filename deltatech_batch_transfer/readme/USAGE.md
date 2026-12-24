## Prepare a batch from purchase/sale orders

1. Go to **Inventory > Warehouse Management > Prepare batch** (menu added by this module).
2. The **Prepare Batch** wizard opens. Fill in:
   - **Partner** — the supplier (purchase mode) or customer (sale mode) whose open
     transfers you want to group.
   - **Responsible** — the user responsible for the batch.
   - **Reference** — optional reference label for the batch.
   - **Mode** — choose *Purchase* (incoming) or *Sale* (outgoing).
   - **Set done qty** — tick to pre-fill done quantities from the product list below;
     leave unticked to keep the demand quantities.
   - **Lines** (visible in Purchase mode) — optional product/quantity list to restrict
     which products are included and at what quantity.
3. Click **Confirm**. The wizard finds all open pickings for the selected partner and
   mode, creates a confirmed batch, assigns availability, and opens the new batch.

![Prepare batch wizard for vendor Beta Materiale SRL in Purchase mode, reference AVZ 7788, Set Done Qty ticked and one product line; Partner (1), Mode (2), the product list (3) and Confirm (4) are highlighted](static/description/en/01_asistent_pregatire_lot.png)

Alternatively, from a **Sale Orders** list view select one or more orders and use the
action **Prepare batch** (bound to the sale order list) — the wizard pre-fills the
customer and sets mode to *Sale*.

![Sales Orders list with the Prepare batch wizard on top: Partner Gamma Retail SRL taken from the orders and Mode Sale; Partner (1), Mode (2) and Confirm (3) are highlighted](static/description/en/02_asistent_din_comenzi_vanzare.png)

## Add a single transfer to a batch

1. Open any transfer (**Inventory > Transfers**) that is not yet in a batch.
2. Click the **Add to batch** button (visible when the transfer has no batch assigned
   and is not in state Done/Cancelled).

![Delivery DC/OUT/00003 for Delta Office SRL, Ready and not in a batch, with the Add to batch button highlighted](static/description/en/03_transfer_buton_add_to_batch.png)
3. The standard Odoo "Add to batch" dialog opens; select or create the target batch
   and confirm.

![Standard Add to batch dialog over delivery DC/OUT/00003, with the options an existing batch transfer and a new batch transfer and the Confirm button highlighted](static/description/en/04_dialog_add_to_batch.png)

## Validate a batch (empty-picking handling)

1. Open the batch (**Inventory > Batch Transfers**).
2. Process the transfers normally (scan barcodes or fill in done quantities).
3. Click **Validate**. The module inspects each picking:
   - Pickings where no move line has a done quantity > 0 are treated according to the
     `deltatech_batch_keep_pickings` parameter (see CONFIGURE).
   - Non-empty pickings proceed to validation as usual.
   - If at least one picking is processed, the pickings that have only reserved, not
     picked quantities are removed from the batch and stay open.

![Outgoing batch with reference Tura dimineață, In progress, with the lines of DC/OUT/00001 and DC/OUT/00002 filled in and the Validate button highlighted](static/description/en/06_lot_livrare_validare.png)

## Print the Deliveries batch report

1. Open a batch transfer.
2. Click **Print > Deliveries** (report bound to batch transfers).
3. A PDF is generated containing the standard delivery document for each picking in
   the batch.

![Deliveries report of the outgoing batch: delivery slips DC/OUT/00002 and DC/OUT/00001 for Gamma Retail SRL, one after the other](static/description/en/07_avize_lot_pdf.png)

## Reading the batch form

The batch form shows three extra fields added by this module:

- **Reference** — free-text identifier, visible next to the picking type.
- **Note** — additional notes for the batch.
- **Direction** — read-only field showing *Incoming* or *Outgoing*.
- **Received** tab — available on incoming batches; lists only move lines that have a
  done quantity > 0 (shown in bold); zero-quantity lines appear muted.

![Incoming batch with Reference AVZ 4521 (1), Direction Incoming (2) and the Received tab (3) listing the two received lines: 40.00 sunflower oil and 100.00 flour](static/description/en/05_lot_receptie_primit.png)
