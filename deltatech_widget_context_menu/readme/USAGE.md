The menu works in every backend list, with no setting. The examples below use **Sales → Orders →
Sales Orders**, with the optional *Status* and *Delivery Date* columns shown (they are hidden by
default; show them from the optional columns toggle at the right of the header).

**Right-click a cell.** Instead of the browser menu, the module's menu opens at the cursor, in four
sections: the column (*Filter on*, *Exclude*, *Group by*, *Copy value*), the related record on a
many2one cell (*Open Customer*, *Copy name*, *Copy ID*), the row (*Open*, *Open in new tab*) and
the row actions (*Duplicate*, *Delete*, *Other actions*). Escape, a click elsewhere or scrolling closes it.

![Sales Orders list with the menu open on the Customer cell of a Ferma Verde SRL order: the Customer, Ferma Verde SRL, Record and Actions sections, each entry with its icon](static/description/en/01_meniu_celula.png)

**Filter on the value.** *Filter on “Ferma Verde SRL”* adds the facet *Customer = Ferma Verde SRL*
and keeps only that customer's orders. Remove it with × like any facet; the same filter chosen twice
gives a single facet.

![The facet Customer = Ferma Verde SRL and the three orders of that customer](static/description/en/02_filtru_valoare.png)

**Exclude the value.** *Exclude “Ferma Verde SRL”* adds *Customer ≠ Ferma Verde SRL*.

![The facet Customer ≠ Ferma Verde SRL; the orders of the other customers remain](static/description/en/03_excludere_valoare.png)

**Selections use their label.** On a *Status* cell the menu offers *Filter on “Quotation”*, not the
technical value.

![The menu on a Status cell, with Filter on “Quotation” highlighted](static/description/en/04_filtru_stare.png)

**Empty cells.** On an empty *Delivery Date* cell the entries become *Filter on “not set”* and
*Exclude “not set”*.

![The menu on an empty Delivery Date cell, with Filter on “not set” highlighted](static/description/en/05_filtru_nesetat.png)

**Dates keep the whole day.** *Filter on* an *Order Date* keeps every order of that day, whatever the
time, in the user's time zone.

![The facet Order Date = 12/11/2026 and the single order of that day](static/description/en/06_filtru_zi.png)

**Group by the column.** *Group by Customer* groups the list and adds the group-by facet. The entry is
shown only on columns that can be grouped and are not grouped already.

![The list grouped by Customer: Atelier Lemn SRL, Ferma Verde SRL and Mobila Nord SRL with their totals](static/description/en/07_grupare_coloana.png)

**Copy the value.** *Copy value* puts the text of the cell, formatted as on screen, in the clipboard
and shows *Copied to the clipboard*.

![The Total cell highlighted and the Copied to the clipboard notification](static/description/en/08_copiere_valoare.png)

**Open the related record.** *Open Customer* opens the customer's form; the breadcrumb leads back to
the list. *Copy name* and *Copy ID* copy its name and database id.

![The Ferma Verde SRL contact form, opened from the menu, with the Sales Orders / Ferma Verde SRL breadcrumb](static/description/en/09_inregistrare_legata.png)

**Open the row.** *Open* opens the order like a left click, *Open in new tab* opens it in a new
browser tab, like Ctrl+click.

![The Record section of the menu with Open and Open in new tab](static/description/en/10_sectiune_inregistrare.png)

**Lists inside a form.** In a one2many list such as the order lines there is no search bar, so the
menu keeps only *Copy value*, *Open* and the related-record entries.

![The order form with the menu open on an order line: Copy value and Open](static/description/en/11_lista_in_formular.png)

**Row actions.** The *Actions* section runs *Duplicate*, *Archive* / *Unarchive* and *Delete* on the
clicked row only, even when other rows are selected. *Other actions* opens a submenu, on hover or
click, with the actions of the list's *Actions* menu, also run on the clicked row only.
Entries the view does not allow are not shown; sales orders have no *Active* field, so no *Archive*.

![The menu on the second order with the Actions section: Duplicate, Delete in red and Other actions, whose submenu shows Accrued Revenue Entry, Cancel, Create invoice(s), Add/Remove Followers, Send an email and Mark Quotation as Sent](static/description/en/12_actiuni_rand.png)

**Confirmation.** *Archive* and *Delete* ask for the same confirmation as the list's *Actions* menu;
*Unarchive* does not.

![The Customers list with the Confirmation dialog: Are you sure that you want to archive this record?, with Archive and Discard](static/description/en/13_confirmare_arhivare.png)

**The browser menu is still there.** Shift, Ctrl or Cmd + right-click, and a right-click in a field
being edited, open the browser's own menu (copy, paste, open link in new tab).
