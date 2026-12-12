Adds a menu to the right-click in the backend lists. A right-click on a cell offers the operations
on the clicked value, without opening the search panel or ticking the row first.

- **Filter and exclude** — *Filter on “Azure Interior”* keeps only the rows with the clicked value,
  *Exclude “Azure Interior”* hides them. The filter appears as a facet in the search bar
  (*Customer = Azure Interior*) and is removed like any other facet. It works on text, numbers,
  selections (with the displayed label), yes/no fields, many2one fields, dates (the same day) and
  empty cells (*not set*).
- **Group by the column** — *Group by Customer* groups the list by the clicked column, for the
  columns that can be grouped.
- **Copy** — *Copy value* puts the text of the cell, formatted as on screen, in the clipboard.
- **Related record** — on a many2one cell, *Open Customer* opens the related record, *Copy name*
  and *Copy ID* copy its name and database id.
- **The row** — *Open* and *Open in new tab* open the clicked row.
- **Row actions** — *Duplicate*, *Archive* / *Unarchive* and *Delete* (with the standard
  confirmation), and, in an *Other actions* submenu, the actions of the list's *Actions* menu, run
  on the clicked row only, even when other rows are selected. Each entry appears only where the
  view allows it.

The browser's own menu is still one key away: Shift, Ctrl or Cmd + right-click, and a right-click
in a field being edited, open it as before. In a one2many or many2many list inside a form, which
has no search bar, the menu keeps only the copy and open entries, without row actions. Filters and groups go through
the standard search, so the user's access rights and companies apply unchanged.

**Odoo Online** — the module contains no Python code, only JavaScript, a style sheet and XML
templates. Besides Odoo.sh and on-premise installations, it can be used on Odoo Online (Custom
plan): download the zip and load it from **Apps > Import Module**.
