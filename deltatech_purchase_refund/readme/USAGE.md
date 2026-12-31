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

## Bill and credit note at once

An order can have both goods received and not billed, and goods returned after they were billed. By default, Odoo
puts both on one document, the returned quantities with minus. To get two documents instead:

1. Go to **Purchase → Configuration → Settings**, section **Invoicing**, and enable **Separate Vendor Credit Note
   for Returns**. The option is off by default and is set for each company.
2. In the list of purchase orders, select the orders and click **Create Bills**.
3. Odoo creates a draft **Vendor Bill** with the quantities to bill and a draft **Vendor Credit Note** with the
   returned quantities, as positive numbers. The chatter of each document has a link to the other one.
4. On each document, enter the number and the date of the vendor's document, check the total and click **Confirm**.

![Purchase settings with the Separate Vendor Credit Note for Returns option](static/description/en/07_setare_documente_separate.png)
![Purchase order with 12 units to bill on the first line and 3 units to refund on the second](static/description/en/08_comanda_mixta.png)
![The vendor bill and the vendor credit note created together](static/description/en/09_factura_si_nota_de_credit.png)
![The credit note: 3 units, a positive total and the link to the bill in the chatter](static/description/en/10_nota_credit_separata.png)

Orders of the same vendor and currency, billed together, give one bill and one credit note. The result is a single
document, as in standard Odoo, when:

- the vendor file is loaded with **Upload Bill**: one file is one document of the vendor;
- the advance to deduct is higher than the quantities to bill.

If the vendor sends one invoice with plus and minus lines, disable the option before you create the bill.

## Notes

- The *Control Policy* of the product decides what is compared with the billed quantity: the received quantity or
  the ordered one.
- For an order in a foreign currency, check the rate on the credit note: Odoo proposes the rate of its date. When
  the refund must follow the rate of the original bill, as for Romanian VAT, change the rate last: changing the
  bill date or the currency resets it.
- Companies that use storno accounting, such as the Romanian ones, see negative amounts in the journal items. This
  is the expected posting.
- The quantity to bill is computed for each order line. When the same line has both a new receipt and a return, only
  the difference is billed or refunded.
- An advance added on the order is deducted from the bill, not from the credit note.
