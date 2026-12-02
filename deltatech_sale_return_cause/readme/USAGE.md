## Return Causes

Go to **Sales > Configuration > Return Causes**. The module installs 12 causes (quality, wrong
shipment, ordered incorrectly by the customer, package not picked up, lost package...). Rename,
reorder (drag the handle), add or archive them (**Active** toggle) to match your process.

![Return Causes list with the 12 default causes, each one active; the Cause and Active columns are highlighted](static/description/en/01_lista_motive_retur.png)

## Setting the Return Cause on an Order

1. Open the returned sales order (**Sales > Orders > Orders**) and go to the **Other Info** tab.
2. In the **Sales** group, pick the **Return Cause** and save.

The first time a cause is set, the order records the **Return Cause Date** (today). The date is not
shown on the form; you find it in **Sales Analysis**. Changing the cause later keeps the first date.

![Sales order, Other Info tab: the Return Cause field (highlighted) has its list of active causes open; Return Amount is 0.00](static/description/en/02_comanda_alegere_motiv.png)

## Return Amount

The return itself follows the standard flow: return transfer, then a credit note from the order
invoice, posted. A daily scheduled action, **Check and Update Return Amount**, then sets the
**Return Amount** of the orders from the last 365 days that have a return cause and at least two
documents under **Invoices**: the total of their posted credit notes, taxes included, in company
currency. The amount is shown with a negative sign (signed credit note total).

![Returned sales order, Other Info tab: Return Cause Does not fit, Return Amount negative and read-only, and the Invoices smart button (highlighted) with the invoice and the credit note](static/description/en/03_comanda_valoare_retur.png)

To enter the amount by hand instead, set the system parameter
`deltatech_sale_return_cause.auto_calculate` to `False` (**Settings > Technical > System
Parameters**, developer mode): the field becomes editable and the scheduled action stops updating it.

If one credit note covers several orders (grouped invoice), its whole total is assigned to each of
them: issue one credit note per order.

## Following and Analyzing Returns

The sales order list has a **Return Cause** column (optional, shown by default).

![Sales order list with the Return Cause column highlighted; three of the four orders have a cause](static/description/en/04_lista_comenzi_motiv.png)

In **Sales > Reporting > Sales** (**Sales Analysis**), group by **Return Cause**, **Return Cause
Date** or **Return Cause (Legacy)**, in the pivot or graph view. The measures are those of the
orders (for example **Total**, taxes included), not the return amount.

![Sales Analysis pivot grouped by Return Cause, with the total and count of the orders for each cause](static/description/en/05_analiza_vanzari_motive.png)
