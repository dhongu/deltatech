For the user:

1. Open any list, for example **Contacts** with the list view. Next to the view switcher buttons
   (list, kanban, …) there are two new buttons: **Grid** and **Frozen columns**.
2. Click **Grid**. The pager disappears and the counter shows the number of all the records
   (e.g. `1-50000 / 50000`). Scroll with the mouse, the keyboard or the scroll bar: the rows of
   the new position appear at once; rows still being read show a grey bar for a moment.
3. Look at the footer: the totals are those of the whole search. Select some records to see the
   totals of the selection. The selection is kept while you scroll; the **Actions** menu
   (export, delete, archive, …) applies to all the selected records.
4. Open **Frozen columns** and pick how many columns stay at the left edge (0 = none). Scroll to
   the right: the selector column and the chosen columns stay in place.
5. Close the list and open it again, also on another browser: the grid mode and the frozen columns
   are as you left them. Click **Grid** again to go back to the pages of 80 records.

Limits:

- Grid mode applies to ungrouped lists. A grouped list is the usual grouped list (with frozen
  columns).
- In grid mode all the rows have the same height; long texts are cut with an ellipsis instead of
  wrapping.
- In an editable list a new line is added at the top of the list. Moving a line with the handle
  (drag and drop) works inside the rows read in the current chunk.
- A list of a view that already has its own type from another module (for example a `js_class`
  of an application) keeps its own behaviour and shows no Grid button.
