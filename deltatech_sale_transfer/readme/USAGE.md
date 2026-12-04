## Configuration

Activate the developer mode: the fields of the module are on the warehouse form, in the
**Technical Information** tab.

1. Open **Inventory → Configuration → Warehouses** and the warehouse the goods come from. In
   **Type auto transfer**, pick the operation type used for the transfers (when empty, the
   **Internal Type** of the warehouse is used).

   ![Warehouse form of Depozit Cluj, Technical Information tab: Type auto transfer highlighted, set to Depozit Cluj: Aprovizionare comenzi](static/description/en/01_depozit_sursa_tip_transfer.png)

2. On the warehouse of the orders, **Group Transfer With Delivery** links the transfer to the sales
   order through the same stock reference as the delivery. Either way, the transfer does not appear
   on the **Delivery** button of the order: find it by its **Source Document**.

   ![Warehouse form of Depozit București, Technical Information tab: the Group Transfer With Delivery checkbox highlighted with an orange frame, unchecked](static/description/en/02_depozit_comanda_grupare.png)

The source is always the first other warehouse of the company.

## Usage

1. Open the sales order in **Sales → Orders → Orders**. The forecast icon next to **Quantity** is red
   for the products the order's warehouse cannot cover. Click **Confirm**.

   ![Quotation S00002 with 5 cables, 60 switches and 50 sockets: the quantities highlighted, with a red forecast icon for the cable and the sockets; the Confirm button highlighted](static/description/en/03_comanda_ciorna_stoc_insuficient.png)

2. On confirmation, the module creates one internal transfer from the other warehouse for the
   missing quantities and posts *Transfer document … was generated* on the order.

   ![Sales order S00002 confirmed: the chatter message Transfer document CLJ/APC/00001 was generated highlighted](static/description/en/04_comanda_confirmata_mesaj_transfer.png)

3. Find the transfer in **Inventory → Operations → Transfers → Internal**, by **Source Document**. It
   holds only the missing quantities: here 5 cables, because the 10 in stock are reserved for another
   order, and 30 sockets (50 ordered − 20 in stock). Each line is capped by the free stock of the
   source warehouse. The transfer is **Ready**; validate it when the goods leave.

   ![Transfer CLJ/APC/00001, Ready, from CLJ/Stock to BUC/Stock with Source Document S00002: Demand 5.00 for the cable and 30.00 for the sockets highlighted](static/description/en/05_transfer_generat.png)

The shortage is taken from the forecasted stock of the order's warehouse after confirmation: stock
reserved for other orders is not counted as available, and planned receipts (e.g. a confirmed
purchase) reduce the transferred quantity. Cancelling the order does not cancel the transfer:
cancel it manually in the source warehouse.
