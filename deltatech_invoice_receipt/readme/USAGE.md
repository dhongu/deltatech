## Generate the Purchase Order from a Vendor Bill

1. Go to **Invoicing > Vendors > Bills** and click **New**.
2. Choose the **Vendor**, enter the **Bill Reference** and the **Bill Date** (it is required),
   then add the lines with storable products. Leave the purchase document empty.
3. Click **Confirm**.

![Draft vendor bill with two storable product lines and no purchase document; the Confirm button and the Bill Date are highlighted](static/description/en/01_factura_furnizor.png)

The bill stays in **Draft**. The lines with storable products that are on no purchase order are put on a
purchase order, and a **Purchases** smart button opens it. A note with a link to the order is posted on the
bill.

![Draft bill after the first confirmation: the Purchases smart button with the generated order is highlighted and the Disc.% column shows the discount of the toner line](static/description/en/02_factura_dupa_confirmare.png)

### Partially Matched Bill

If a storable product on an unmatched bill line is already on a purchase order linked to the bill, with a line not
matched to this bill or with a quantity left to bill, **Confirm** stops, lists the products and changes nothing.
Match the bill lines with the **PO Matching** smart button, then click **Confirm** again. For a real additional quantity,
update the purchase order first.

When the order line is already fully billed through this bill, a further line with the same product, such as free
goods, is added to the order as a new line.

If the bill uses another tax mode (*Tax Incl.* / *Tax Excl.*) than the single purchase order its other lines come
from, **Confirm** stops and adds nothing. While the bill is a draft, switch it to the order's tax mode, correct the
unit prices (they are not recalculated) and click **Confirm** again.

If that single purchase order is in another currency than the bill, the new lines are added to it and the order keeps
its currency: the unit price is converted from the bill currency at the bill date. For example, with a rate of
2 EUR = 1 USD, a bill line of EUR 100 is added to a USD order at USD 50.

## Confirm the Order and Post the Bill

1. Click the **Purchases** smart button. The order is a request for quotation with the vendor, the bill
   reference, the tax mode (*Tax Incl.* / *Tax Excl.*), the products, quantities, prices, discounts, taxes and
   analytic distribution of the bill. Its untaxed amount, taxes and total match the bill.
2. Click **Confirm Order**.

![Generated request for quotation: vendor reference, two lines with the discount column; the Confirm Order button and the vendor reference are highlighted](static/description/en/03_comanda_generata.png)

![Confirmed purchase order with the Receipt smart button and the billed quantities](static/description/en/04_comanda_confirmata.png)

3. Go back to the bill and click **Confirm** again. If the order is not confirmed yet, the bill is not
   posted and the notice *Please confirm purchase order before posting invoice* appears.

![Posted vendor bill, state Posted, one line of 5 units with 21% tax](static/description/en/05_factura_postata.png)

## Receipt Validated with the Bill

When the bill is posted, the receipt of the order is validated with the ordered quantities and the stock
valuation entry, when there is one, takes the bill date. Open it from **Inventory > Operations > Receipts** or from the order.

![Receipt in the Done state, received from the vendor, source document the vendor bill reference, demand and quantity both 5](static/description/en/06_receptie_validata.png)

The accounting entries come from Odoo standard: the bill, and the stock valuation entry of the receipt.

![Journal Items tab of the posted bill: raw materials debit, deductible VAT debit, vendors credit](static/description/en/07_nota_factura.png)

![Stock valuation entry of the receipt: goods debit and raw materials credit, journal Stock Valuation](static/description/en/08_nota_stoc.png)

## Company of the Generated Order

The order takes the company of the bill, whatever company is active when you click **Confirm**. Check it in
the **Other Information** tab of the order, field **Company**.

![Generated order, Other Information tab: the Company field shows the company of the bill](static/description/en/09_comanda_compania_facturii.png)

## Negative Quantities on a Purchase Order

A line with a negative quantity of a storable product on a purchase order creates a separate return transfer
to the vendor when the order is confirmed. Increasing the negative quantity later adds only the difference.
The return transfer is validated manually.

![Confirmed purchase order with a line of minus 3 units at 25 and the Receipt smart button](static/description/en/10_comanda_linie_negativa.png)

![Return transfer to the vendor in the Ready state with 3 units and the Validate button](static/description/en/11_transfer_retur.png)
