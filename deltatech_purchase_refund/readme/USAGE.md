1. Validate the return of the goods to the vendor. On the purchase order, the *Received* quantity is now lower
   than the *Billed* one.
2. Click **Vendor Bills** on the order, then **New**. The new document is a **Vendor Credit Note** with the vendor
   filled in. Its *Bill Date* comes from the *Expected Arrival* of the order: replace it with the date of the
   vendor's document, and enter the document number in *Bill Reference*.
3. Select the order in the **Purchase Order** field. The lines are filled with the quantity billed in excess, as a
   positive number, at the price and with the taxes of the order. Lines with nothing to refund get a zero quantity
   and can be deleted.
4. Check the total against the vendor's document and click **Confirm**. The billed quantity of the order goes down
   by the refunded quantity as soon as the credit note is saved, even in draft.

You can also start from **Invoicing → Vendors → Refunds → New**: choose the vendor first, then the purchase order.

![Purchase order with 7 units received and 10 billed](static/description/en/01_comanda_dupa_retur.png)
![New vendor credit note with the Purchase Order field highlighted](static/description/en/02_nota_credit_noua.png)
![Credit note filled from the order: 3 units and a positive total](static/description/en/03_nota_credit_completata.png)
![Journal items of the posted credit note](static/description/en/04_nota_contabila.png)
![Purchase order after the credit note, with 7 units received and 7 billed](static/description/en/05_comanda_dupa_nota_credit.png)
![Journal items of a credit note in EUR, with the amounts in both currencies](static/description/en/06_nota_contabila_valuta.png)

Notes:

- The *Control Policy* of the product decides what is compared with the billed quantity: the received quantity or
  the ordered one.
- For an order in a foreign currency, check the rate on the credit note: Odoo proposes the rate of its date. When
  the refund must follow the rate of the original bill, as for Romanian VAT, change the rate last: changing the
  bill date or the currency resets it.
- Companies that use storno accounting, such as the Romanian ones, see negative amounts in the journal items. This
  is the expected posting.
