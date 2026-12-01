## Search and Display Options

1. Go to **Inventory > Configuration > Settings** and scroll to the **Products** section.
2. Tick **Alternative Search** so that typing an alternative code in a product field finds the
   product. Below it, **Alternative Limit** caps the products added by alternative code (0 = no
   cap) and **Minimum Length** is the number of characters from which the alternative codes are
   searched.
3. Optionally tick **Code Before Name** (the product selection list shows `[code] name`) and
   **Show Stock in Dropdown** (the list shows the quantity on hand of storable products).
4. Click **Save**.

![Inventory settings, Products section: Alternative Search ticked with Alternative Limit 10 and Minimum Length 3, Code Before Name and Show Stock in Dropdown ticked, all highlighted](static/description/en/01_setari_cautare_alternativa.png)

## Adding Alternative Codes to a Product

1. Open **Inventory > Products > Products** (or **Sales > Products > Products**) and select the
   product.
2. Go to the **Alternative** tab and click **Add a line**. Enter one code per line in the
   **Code** column.
3. Drag the handle to reorder the codes.
4. Tick **Hide** on a code you do not want displayed (for example an old code). A hidden code is
   still searchable.
5. Save.

![Product form, Alternative tab: four codes, the last one hidden](static/description/en/02_produs_tab_alternative.png)

On the **General Information** tab, **Alternative Code** shows the visible codes joined with `; `.
**Used For** is a free text field, for example the compatible machines.

![Product form, General Information tab: Alternative Code and Used For highlighted](static/description/en/03_produs_cod_alternativ.png)

## Searching by Alternative Code

In the product list, the **Alternative Code** column shows the codes of each product. Type a code
in the search bar and choose **Search Alternatives for: …**. The search bar also searches **Used
For** and **Vendor Code** (the vendor's product code).

![Product list with the Alternative Code column and the search options for W 712](static/description/en/04_lista_produse_cautare_cod.png)

With **Alternative Search** enabled, type an alternative code in the product field of a sales
order, a purchase order, a transfer or any other product field: the product with that code is
proposed together with the products found by name and internal reference. The field's own
restrictions still apply (for example, a product that cannot be sold is not proposed on a sales
order).

![Request for quotation: OC 90 typed on a new line finds [FU-1001] Filtru ulei motor, with its stock](static/description/en/05_comanda_achizitie_cautare_cod.png)

## Alternative Code on Orders and Transfers

The **Alternative Code** column is available, hidden by default, on sales order lines, purchase
order lines and transfer operations. To show it, click the optional columns button on the right
of the column headers and tick **Alternative Code**. The column is read-only and shows the visible
codes of the product.

![Sales order with the Alternative Code column shown on the lines](static/description/en/06_comanda_vanzare_coloana_cod.png)

![Receipt, Operations tab, with the Alternative Code column shown](static/description/en/07_receptie_coloana_cod.png)

## Splitting Codes Entered on One Line

Codes imported on one line and separated by `;` or `,` (for example
`GDB1330; 0 986 424 795, 8DB 355 019-311`) are split into one line per code by the scheduled
action **Alternative: Split multi-code records**. It is inactive after installation.

1. Activate the developer mode and go to **Settings > Technical > Automation > Scheduled
   Actions**.
2. Open **Alternative: Split multi-code records** and switch on **Active**, or click **Run
   Manually** for a single run.

![Scheduled action Alternative: Split multi-code records, with Active and Run Manually highlighted](static/description/en/08_actiune_planificata_separare.png)

The first code stays on the original line; the others become new lines with the same sequence and
**Hide** flag. Spaces inside a code are kept, and a code the product already has is not created
again.

![Product Alternative tab after the split: three separate codes](static/description/en/09_produs_coduri_separate.png)
