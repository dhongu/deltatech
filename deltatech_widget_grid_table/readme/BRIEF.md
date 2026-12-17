# Brief: deltatech_widget_grid_table

## Request

> Build a new Odoo 20 module that brings to the backend list view the behaviour of the
> `sap.ui.table.Table` control of OpenUI5: virtual scrolling through tens of thousands of rows
> without paging, rendering only the visible rows and loading the data in chunks; left frozen
> columns whose number is chosen by the user and remembered per user and view; grouping,
> selection, footer totals, inline editing and the actions on the selection keep working, or
> their limits are documented. — 10.12.2026, after the OpenUI5 vs Odoo 20 analysis
> (https://claude.ai/artifact/6iPEDGNwVN379itSaCUXjF, Grid Table, wave 2).

Market check (apps.odoo.com, 19.0 and 20.0, 10.12.2026): frozen columns exist
(`sm_freeze_column`, `freeze_header`); for lists there is only *infinite scroll*
(`web_list_kanban_infinite_scroll_ss`, `as_list_infinite_scroll`), which appends every loaded
row to the page, so the page grows with the list. No module keeps the page size bounded.

## Purpose

An Odoo list shows 80 rows per page; reading a list of 50 000 stock moves, journal items or
products means clicking the pager hundreds of times, and the totals in the footer are the
totals of the page only. With this module the user scrolls the whole list in one go, the
browser draws only the rows on screen, the footer shows the totals of the whole search, and the
first columns (reference, partner, product) stay visible while scrolling to the right.

## Who operates

Any internal user (`base.group_user`) who opens a list. The developer or consultant can make a
list view start in grid mode with `js_class="grid_table"`.

## Scope

- Suite and technical name: `deltatech` / `deltatech_widget_grid_table`
- New module, paid: 39 EUR, OPL-1.
- `depends`: `web` only. The view is generic; the tests use their own models (Hoot) or
  `res.partner` (Python), so no business dependency is added.
- New models: `deltatech.grid.table.preference` (user, view key, grid on/off, number of frozen
  columns). One row per user and view; each user reads and writes only their own rows
  (`ir.access` with the domain `user_id = user.id`).
- Standard models extended: none.

## Flow

1. The user opens a list (ungrouped) and clicks the **Grid** button next to the view switcher
   buttons. The pager disappears; the record counter shows the total number of records.
2. The user scrolls with the mouse, the scroll bar or the keyboard: the rows on screen are
   drawn at once; rows whose data is not loaded yet show as grey placeholders and fill in as
   soon as their chunk arrives.
3. The footer, a fixed line at the bottom of the list, shows the totals of the columns with
   `sum`/`avg`/`min`/`max` over the whole search; with records selected, it shows the totals of
   the selection (standard rule).
4. The user opens the **Frozen columns** menu of the Grid button and picks 0–5: the first
   columns stay in place while the list scrolls horizontally.
5. On the next visit, on any browser, the list opens in the same mode with the same frozen
   columns.
6. Grouping the list (search panel *Group By*) shows the standard grouped list; frozen columns
   still apply. Removing the grouping brings the grid back.

## Acceptance criteria

- **CA1:** On an ungrouped list of 50 000 records with grid mode on, the counter shows
  `50000` (no `+`), there is no pager, and the page contains at most 150 data rows (`tr.o_data_row`)
  whatever the scroll position.
- **CA2:** Scrolling to the middle (or the end) of the list shows the records of that
  position in the current sort order, e.g. the record at position 25 000; the data is fetched
  with `web_search_read` calls of at most 200 records each.
- **CA3:** The footer total of a `sum` column equals the total of the column over the whole
  search domain (not of the loaded rows); with some records selected, it equals the total of the
  selected records.
- **CA4:** Records selected at the top of the list stay selected after scrolling to the end and
  back; the selection counter keeps counting them, and an action of the *Actions* menu
  (e.g. *Export*, *Delete*, *Archive*) receives all of them. *Select all* selects the whole domain.
- **CA5:** In an editable list (`editable="bottom"`/`"top"`), a cell can be edited and saved in
  grid mode; scrolling away from a modified row saves it first (as the pager does); if the save
  fails, the list does not move.
- **CA6:** With N frozen columns chosen (N = 1..5), the selector column and the first N visible
  columns stay at the left edge while scrolling horizontally; with 0, the list scrolls as usual.
- **CA7:** The grid on/off choice and the number of frozen columns are saved for the current user
  and view: another user does not see them, and they come back after a reload.
- **CA8:** A list view with `js_class="grid_table"` opens in grid mode for a user with no saved
  preference.
- **CA9:** Grouping the list shows the standard grouped list (pager of groups, group totals);
  frozen columns still apply; removing the grouping returns to the grid.
- **CA10:** With grid mode off, the list behaves exactly as the standard one (pager, 80 rows).

## Edge cases

- **Multi-company / record rules:** every call is a standard ORM call made as the user, so
  rules and allowed companies apply; the count and the totals use the same domain.
- **Records changed by someone else while scrolling:** each chunk is read when needed, so the
  list may show a record twice or skip one if the data changes between two chunks (same as the
  standard pager). A reload (search again) realigns.
- **Variable row heights:** rows are drawn with a fixed height (the height of the first row);
  cell text that would wrap is cut with an ellipsis in grid mode.
- **Creating a record inline** in grid mode: the new row is added at the top of the list
  (the list scrolls to the top first).
- **Drag-and-drop resequencing** (`handle` widget) works only inside the loaded chunk; on a
  list with a handle field, sort by the handle to keep the order meaningful.
- **Sample data / no records:** grid mode is not used; the standard helper is shown.
- **Other `js_class` list views** built before this module load keep their own behaviour.

## Decisions taken

| Decision | Chosen | Reason |
|---|---|---|
| Suite | `deltatech` (asked) | Next to `deltatech_widget_list_tree` and `deltatech_widget_wizard`. |
| Price | 39 EUR (asked) | Large effort; no competitor offers bounded virtual scrolling. |
| How grid mode is turned on | Button next to the view switcher, remembered per user and view; `js_class="grid_table"` starts in grid (asked) | Same pattern as `deltatech_widget_list_tree`. |
| Where preferences live | Server, own model, own rows only (asked) | Follows the user on any browser; depends only on `web`. |
| Grouped lists | Standard grouped rendering; grid mode only for ungrouped lists | Virtualising nested groups is a different feature; groups are already paged by Odoo. |
| Footer line | Sticky at the bottom of the list in grid mode, opaque | Otherwise the totals would come after the last of tens of thousands of rows. |
| Footer totals | Over the whole domain with one `formatted_read_group` call (same aggregators as grouped lists) | Totals of the loaded chunk would change while scrolling and be meaningless. |
| Chunk size | 200 records per `web_search_read`; rows drawn = visible rows + one screen above and below | Keeps each call small and the DOM bounded (UI5 uses the same "threshold" idea). |
| Row index computation | Own O(1) computation for fixed-height rows, same buffer rule and throttled scroll listener as `useVirtualGrid` | `useVirtualGrid` keeps a cumulative size array per row (O(n) memory and work per change); with fixed heights the position is a division. Columns are not virtualised: list columns are few. |
| Frozen columns choice | 0–5, from a dropdown on the Grid button | Matches UI5 `fixedColumnCount`; more than 5 leaves no room to scroll. |
| Inline creation | New row at the top of the list | The end of a 50 000-row list is not the end of the loaded chunk. |
| No Odoo Online import | The module has Python code (preferences model) | Consequence of storing preferences on the server. |

## Open decisions

None.

## Out of scope

- Virtual scrolling inside grouped lists and inside one2many/many2many lists of a form.
- Virtual (horizontal) rendering of columns; frozen columns on the right.
- Variable row heights, row grouping by drag in the header, column reordering by drag.
- Kanban infinite scroll.
- A global setting to force grid mode on all lists (possible later version).
