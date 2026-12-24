1. Open a request for quotation (**Purchase → Orders → Requests for Quotation**), in **RFQ** or
   **RFQ Sent** state, and fill in **Vendor Reference** with the number of the vendor bill. Click
   **Confirm, Receipt and Bill**. Use it only for goods received in full together with the vendor
   bill; for goods received on a delivery note only, use **Receipt Notice** (step 6).

   ![Request for quotation in RFQ Sent state, with the Confirm, Receipt and Bill button and the Vendor Reference highlighted](static/description/en/01_cerere_oferta_trimisa.png)

2. Confirm the prompt with **Ok** only when the goods arrived in full, with the quantities and
   prices of the order.

   ![Confirmation dialog asking whether to make the automatic receipt with the order quantities and prices](static/description/en/02_dialog_confirmare.png)

3. The order is confirmed, its receipt is validated with the ordered quantities and the vendor bill
   opens in draft. Check the lines, set the **Bill Date** and the bill reference from the vendor
   document, then confirm the bill.

   ![Draft vendor bill created from the order, with the ordered quantity and price](static/description/en/03_factura_ciorna.png)

4. Back on the order, **Received** and **Billed** show the ordered quantity, and the **Receipt** and
   **Vendor Bills** smart buttons open the created documents.

   ![Purchase order with Received and Billed filled in and the Receipt and Vendor Bills smart buttons highlighted](static/description/en/04_comanda_receptionata_facturata.png)

5. The receipt is **Done**; its **Source Document** is the vendor reference, or the order number
   when the reference is empty. Its **Invoice** button opens the vendor bills of the order.

   ![Done receipt with the Invoice button and the Source Document highlighted](static/description/en/05_receptie_validata.png)

6. On a confirmed order, **Receipt and Bill** receives and bills it the same way, and **Receipt
   Notice** marks its ready receipts as received on a delivery note and opens them.

   ![Confirmed purchase order with the Receipt and Bill and Receipt Notice buttons highlighted](static/description/en/06_comanda_confirmata.png)

7. **Receipt Notice** does not validate anything: the receipt stays **Ready**, to be validated
   with **Validate** after counting the goods.

   ![Receipt opened by Receipt Notice, in Ready state, with the Validate button highlighted](static/description/en/07_receptie_aviz.png)

8. The action stops with a message and changes nothing when the order still needs a manager's
   approval, when a receipt cannot be validated, or when the order has nothing left to bill.

   ![Invalid Operation dialog: there is nothing to bill on the purchase order](static/description/en/08_eroare_nimic_de_facturat.png)
