## Usage

The sales analysis gets a *Partner Email* field, available to **Sales / Administrator** users only.

1. Open *Sales → Reporting → Sales* and switch to the **Pivot** view (table icon, top right).

   ![Sales analysis in pivot view](static/description/en/01_analiza_vanzari.png)

2. Open the search bar menu (the arrow at the right of the bar). Under **Group By**, pick **Partner Email** in the **Custom Group** list. The rows are grouped by customer email, with totals per address. For a filter, use **Filters → Custom Filter...**, field **Partner Email**.

   ![Sales analysis grouped by Partner Email](static/description/en/02_grupare_email.png)

3. Salespeople (without the **Administrator** role) still use the analysis as before, but **Partner Email** is not in their **Custom Group** list, and an explicit read, filter or grouping on it is refused with an access error.

   ![Salesperson view: Partner Email missing from Custom Group](static/description/en/03_agent_fara_email.png)

The email shown is the current one from the customer's contact, not a copy kept on the order.
