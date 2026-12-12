Scroll through the whole list of a model — tens of thousands of stock moves, journal items or
products — without the pager, keep the first columns in view while scrolling to the right, and
read in the footer the totals of the whole search. Inspired by the grid table of OpenUI5
(`sap.ui.table.Table`).

- **Virtual scrolling** — a **Grid** button next to the view switcher buttons turns the list
  into one long list. The browser draws only the rows on screen (a few dozen, whatever the size of
  the list) and the records are read from the server in chunks of 200, as you scroll. The counter
  shows the exact number of records.
- **Totals of the whole search** — in grid mode the footer is a fixed line at the bottom of the
  list and shows the totals (`sum`, `avg`, `min`, `max`) of all the records of the search, not of
  the loaded rows; with records selected, of the selection.
- **Frozen columns** — pick 0 to 5 columns that stay at the left edge while the list scrolls to
  the right, like the reference and the partner of a long table. This also works with the grid
  mode off and in grouped lists.
- **Remembered per user and view** — the grid mode and the number of frozen columns are saved on
  the server for each user and each list view, so they come back on any browser.
- **Still the Odoo list** — selection (kept while scrolling), the actions of the selection, export,
  inline editing and creation, sorting and searching work as before. Grouping shows the usual
  grouped list. A list view declared with `js_class="grid_table"` opens in grid mode.
