**Print a document**

Open the document, for example a customer invoice, click the gear icon next to its number, then
**Print** and choose the report (here **Invoice PDF**). The **Print** button in the invoice header works
the same way.

![Posted customer invoice INV/2026/00001, a consulting line on account 704000 with 21% VAT, total 1,210.00 lei; the gear menu is open, with the Print submenu and Invoice PDF highlighted](static/description/en/01_meniu_tiparire.png)

The report opens right away in a new browser tab, in the browser's PDF viewer, ready to read, print or
save. Nothing is added to the downloads folder. Allow pop-ups for the Odoo address in the browser: if the
new tab is blocked, the report falls back to the standard download.

![Invoice INV/2026/00001 as it opens in the new tab, with the company header, the customer, the invoice line and the total](static/description/en/02_raport_tab_nou.png)

On phones and tablets, and for reports printed through an IoT box, the standard Odoo download is kept.

**Keep the standard download for a report**

Activate the developer mode and go to **Settings > Technical > Actions > Reports**. Find the report, for
example **Invoice PDF** on `account.move`.

![Reports list with the Action Name, Model Name, Template Name and Report Type columns; the Invoice PDF row is highlighted](static/description/en/03_lista_rapoarte.png)

Open it, go to the **Advanced Properties** tab, check **Direct Download** and save. The report is
downloaded as a file again, both from the **Print** menu and from the document buttons that print the
same report; the other reports keep opening in a new tab. The **Print** button in the invoice header
prints the default PDF template of the customer or journal (by default **Invoice PDF**), so check
**Direct Download** on that report.

![Invoice PDF report form, Advanced Properties tab, with Direct Download checked](static/description/en/04_descarcare_directa.png)
