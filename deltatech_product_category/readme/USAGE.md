1. Activate the debug mode and open **Settings > General Settings**. In
   the **Companies** block, untick **Share product category to all
   companies** and click **Save**. Ticked (the default), every company
   sees all the categories; unticked, each company sees only its own
   categories and the shared ones. Each save puts the standard categories
   (Goods, Expenses, Services, and All in databases migrated from 18.0)
   back without a company.

   ![General Settings in debug mode, Companies block: the Share product category to all companies checkbox, unticked, and the Save button highlighted](static/description/en/01_setare_partajare.png)

2. Open **Inventory > Configuration > Categories** and set the
   **Company** of each category, under **Parent Category**. A new category
   gets the current company; leave the field empty for a category shared
   by all companies.

   ![Category form Materii prime mobilier: empty Parent Category and the Company field, highlighted, set to Demo Mobilier SRL](static/description/en/02_categorie_companie.png)

3. With the first company active (company switcher, top right), the list
   shows the shared categories and the categories of that company, not
   those of the other company.

   ![Categories list with Demo Mobilier SRL active: Expenses, Goods, Services, the demo categories Furniture and Home Construction and Materii prime mobilier, without Mărfuri distribuție](static/description/en/03_categorii_companie_a.png)

4. Switch to the second company: its own category appears, the first
   company's categories are hidden. With both companies ticked in the
   switcher, the list shows the categories of both.

   ![Categories list with Demo Distribuție SRL active: Expenses, Goods, Mărfuri distribuție and Services, without Materii prime mobilier and the demo categories](static/description/en/04_categorii_companie_b.png)

5. A new product (**Inventory > Products > Products > New**) gets the
   current company in the **Company** field of the **General
   Information** tab, and its **Category** can be chosen only among the
   categories of the companies active in the switcher and the shared ones. Clear **Company** before saving a
   product shared by all companies.

   ![New product form, General Information tab: the Category and Company fields highlighted, Company filled by default with Demo Mobilier SRL](static/description/en/05_produs_companie_implicita.png)

## Before unticking the setting

On installation, the existing categories (the standard ones included) get
the current company of the installing user. While the setting stays
ticked this makes no difference. Before unticking it, open the categories
that must stay shared and clear their **Company**; the standard categories
are cleared when the settings are saved.
