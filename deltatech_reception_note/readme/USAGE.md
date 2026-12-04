1. Open a confirmed purchase order of *Type* *Normal* in *Purchase > Orders > Purchase Orders*.
   The *Received* column shows what has already arrived.

   ![Purchase order P00101 of type Normal: 4 of the 10 chairs received, no desk received yet](static/description/en/01_comanda_normala.png)

2. From the *Actions* menu (gear icon next to the order number), choose *Create reception note* and
   click *Apply*. The action is available on the order form only.

   ![The Create reception note wizard opened over order P00101, with the Apply button](static/description/en/02_asistent_creare_nota.png)

3. The wizard creates an order of *Type* *RFQ Only* in the *RFQ Sent* state, with the quantities not
   received yet and the prices and taxes of the source order, and cancels the *Ready* receipts of
   the source order. Find it in *Purchase > Orders > Requests for Quotation*. An *RFQ Only* order
   cannot be confirmed.

   ![RFQ-only order P00102 in the RFQ Sent state, with the Date sent filled in, 6 chairs and 4 desks still expected](static/description/en/03_rfq_doar_cereri.png)

4. An *RFQ Only* order can also be entered by hand: choose *Type* *RFQ Only*, add the products and
   click *Set as sent*. Only sent RFQ-only orders are consumed by reception notes.

   ![A draft RFQ-only order P00105 with the Set as sent button](static/description/en/04_rfq_manual_setare_trimis.png)

5. When goods arrive, go to *Purchase > Reception notes > Prepare reception note* and click *New*.
   The new order gets *Type* *Reception Note*.

   ![The Prepare reception note list with the draft reception note P00103](static/description/en/05_lista_note_receptie.png)

6. Fill in the vendor, the *Delivery Note No* of the vendor and the products and quantities actually
   delivered, then click *Confirm Order*.

   ![Reception note P00103 with Delivery Note No AV-2026-118, Ignore quantities unticked and the Confirm Order button](static/description/en/06_nota_receptie.png)

7. On confirmation, the quantities of the note are taken from the sent *RFQ Only* orders of the same
   vendor and company, oldest first, in the unit of measure of the product, and the receipt is
   created as usual.

   ![RFQ-only order P00102 after the reception note: 2 chairs and 0 desks left](static/description/en/07_rfq_consumat.png)

8. *Purchase > Reception notes > To arrive* lists the incoming transfers in the *Ready* state.
   Open the receipt of the note and validate it.

   ![The To arrive list with the receipt of reception note P00103 in the Ready state](static/description/en/08_receptii_pe_drum.png)

9. If a product or a quantity of the note is not found on a sent *RFQ Only* order, the confirmation
   stops with a message and nothing is consumed.

   ![The Invalid Operation message: the Birou reglabil Flex product is not found in a sent RFQ](static/description/en/09_eroare_cantitate.png)

10. To receive the goods anyway, tick *Ignore quantities* and click *Confirm Order* again. Only what is
    found on the RFQ-only orders is consumed, and the forced quantities are listed in the chatter.

    ![Reception note P00104 confirmed with Ignore quantities ticked and the forced quantity in the chatter](static/description/en/10_cantitati_fortate.png)

11. In *Purchase > Orders > Requests for Quotation*, the *Empty* filter shows the RFQ-only orders
    that were fully consumed, and *Not empty* the ones still waiting for goods.

    ![Requests for Quotation filtered on Empty: the consumed RFQ-only order P00102](static/description/en/11_rfq_goale.png)

12. *Purchase > Reception notes > To invoice* lists the incoming transfers in the *Done* state,
    invoiced or not.

    ![The To invoice list with the done receipts of P00101 and P00103](static/description/en/12_receptii_de_facturat.png)
