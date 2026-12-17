1. Open a list, for example **Contacts** with the list view. Next to the view switcher buttons
   there are two new buttons, with icons only: **Grid** and **Frozen columns**. The standard list
   shows pages of 80 rows and counts up to 10,000 (`1-80 / 10000+`).

   ![The Contacts list with the pager 1-80 / 10000+ and the Grid and Frozen columns buttons next to the view switcher](static/description/en/01_lista_standard_buton_grila.png)

2. Click **Grid**. The button stays pressed and the pager becomes a counter of all the records
   (`1-50002 / 50002`, no `+`); the page arrows are inactive.

   ![The Contacts list in grid mode: the Grid button pressed and the counter 1-50002 / 50002](static/description/en/02_grila_pornita.png)

3. Scroll with the mouse, the keyboard or the scroll bar: the rows of the new position appear at
   once; rows still being read show a grey bar for a moment. Halfway down the bar you see the
   records around position 25,000.

   ![The Contacts list scrolled halfway, showing Client 24991 to Client 25010](static/description/en/03_derulare_mijloc.png)

4. A list declared with `js_class="grid_table"` opens in grid mode. The footer is a fixed line at
   the bottom of the list and shows the totals of the whole search, not of the rows on screen.

   ![A product list opened in grid mode, with the fixed footer showing the Sales Price total of the 2,000 products](static/description/en/04_js_class_totaluri.png)

5. Select some records: the footer shows the totals of the selection.

   ![Three products selected; the fixed footer shows their total, 45.00](static/description/en/05_totaluri_selectie.png)

6. The selection is kept while you scroll: select two rows at the top, scroll to the end and select
   one more; the counter shows `3 selected` and the **Actions** menu (export, archive, delete, …)
   applies to all of them.

   ![The Contacts list scrolled to the end with 3 selected and the Actions menu open](static/description/en/06_selectie_actiuni.png)

7. In an editable list, click a cell and type: the row is saved when you leave it. Scrolling away
   from a modified row saves it first; if the save fails, the list does not move.

   ![A product row being edited in grid mode, with the Sales Price cell set to 125.00](static/description/en/07_editare_in_linie.png)

8. Open **Frozen columns** and pick how many columns stay at the left edge (None, 1 to 5).

   ![The Frozen columns menu open, with None and 1 to 5](static/description/en/08_meniu_coloane_inghetate.png)

9. On a list wider than the screen, scroll to the right: the selector column and the chosen columns
   stay in place. Close the list and open it again, also on another browser: the grid mode and the
   frozen columns are as you left them.

   ![A wide contacts list scrolled to the right, with Reference and Name frozen at the left edge](static/description/en/09_coloane_inghetate_derulare.png)

10. Grouping the list shows the usual grouped list, with the frozen columns; removing the grouping
    brings the grid back. Click **Grid** again to go back to the pages of 80 records.

    ![The contacts list grouped by Country, with the Bulgaria group open and two frozen columns](static/description/en/10_grupare_lista_standard.png)

Limits:

- Grid mode applies to ungrouped lists. A grouped list is the usual grouped list (with frozen
  columns); when it scrolls to the right, the group name leaves the screen.
- In grid mode all the rows have the same height; long texts are cut with an ellipsis instead of
  wrapping.
- In an editable list a new line is added at the top of the list. Moving a line with the handle
  (drag and drop) works inside the rows read in the current chunk.
- Some list views that already have their own type from another module (a `js_class` of an
  application) keep their own behaviour and show no Grid button.
