Use the module when a purchase order is invoiced in excess: goods already billed were returned to
the vendor, or the ordered quantity was reduced after the bill.

**1. Check the purchase order.** In *Purchase > Orders > Purchase Orders*, open the order and compare
the quantities on the line: 10 units are billed, only 7 are still received. Then click *Vendor Bills*.

![Purchase order with 10 units billed and 7 received, and the Vendor Bills button](static/description/en/01_comanda_dupa_retur.png)

**2. Create the credit note.** From the bill, click *New*. Because the order is invoiced in excess, the
new document is a vendor credit note. Set the *Bill Date* and the *Bill Reference* from the vendor's
document: the date is prefilled with the expected arrival of the order.

![New vendor credit note with the empty Purchase Order field](static/description/en/02_nota_credit_noua.png)

**3. Select the purchase order.** Choose the order in the *Purchase Order* field. The lines are added
with the quantity invoiced in excess, as positive values. Compare the total with the vendor's
document, delete the lines with a zero quantity, then click *Confirm*.

![Vendor credit note filled with 3 units and its total](static/description/en/03_nota_credit_completata.png)

**4. Check the journal entry.** The expense (or stock) and the deductible VAT decrease, and so does the
amount due to the vendor. With the Romanian chart of accounts the entry is reversed with negative
amounts on the same side.

![Posted vendor credit note, Journal Items tab: 604000 debit -300 lei, 442600 VAT deductible debit -63 lei, 401100 credit -363 lei](static/description/en/04_nota_contabila.png)

**5. Check the order again.** The billed quantity is now equal to the received one.

![Purchase order with 7 units received and 7 billed](static/description/en/05_comanda_dupa_nota_credit.png)

**Foreign currency.** The credit note takes the currency of the order. Odoo proposes the exchange rate
of the credit note date; if you need the rate of the original bill, set it on the draft document
before you confirm it. Set the date and select the order first: changing the date or the currency
resets the rate.

![Posted credit note in EUR at 1 RON = 0.200000 EUR: 604000 -90 EUR / -450 lei, 442600 -18.90 EUR / -94.50 lei, 401100 108.90 EUR / -544.50 lei](static/description/en/06_nota_contabila_valuta.png)

**Invoicing policy.** For products invoiced on received quantities, the excess appears after the
return. For products invoiced on ordered quantities, it appears after you reduce the quantity on the
order.
