# Brief: deltatech_widget_context_menu

## Request

> „ar fi util daca in Odoo am adauga un meniu la clik dreapta ?” — then „da, fă brieful” (2026-12-12).

Agreed in the discussion: a right-click menu in backend list views, with row actions, cell
actions (filter / exclude / group by / copy) and many2one actions; the cell menu is the MVP
priority; candidate for Odoo Apps (generic, no localization).

## Purpose

Users who work in large lists (consultants, accountants, sales and warehouse operators) need
several clicks for frequent operations: filtering on a value they already see in the list
requires opening the search panel and rebuilding the condition; duplicating, archiving or
running a server action on one row requires ticking the row and then searching the gear menu.
With this module, a right-click on a cell opens a menu with these operations, applied to the
clicked row and the clicked value.

## Who operates it

Any internal user (`base.group_user`) working in a backend list view. No new group: each
action is shown only if the user can already do it from the standard interface.

## Scope

- Suite and technical name: `deltatech` / `deltatech_widget_context_menu` (UI module prefix
  `deltatech_widget_`; the suite already holds `deltatech_list_view`, which patches the same
  renderer).
- New module or extension of: new module (see D1).
- `depends`: `web` only — the list renderer, the search model, the dropdown/popover and the
  clipboard utilities all live in `web`.
- New models: none.
- Extended standard models: none. The module is data-only (JavaScript, SCSS, translations),
  like `deltatech_list_view`, so it can be imported on Odoo Online.
- Frontend: a patch on `ListRenderer` (`@web/views/list/list_renderer`) listening to
  `contextmenu` on `tbody` cells, and a `ContextMenu` Owl 3 component (`props = useProps(...)`)
  shown through the popover service at the cursor position.

## Flow

1. The user opens a list view (e.g. *Sales › Orders*).
2. The user right-clicks a cell, e.g. *Customer = Azure Interior* on one row.
3. A menu opens at the cursor with three sections: the value (*Filter on „Azure Interior”*,
   *Exclude „Azure Interior”*, *Group by Customer*, *Copy value*), the related record when the
   cell is a many2one (*Open Customer*, *Copy name*, *Copy ID*), and the row (*Open*, *Open in
   new tab*).
4. The user picks an entry; the menu closes and the action is applied (a facet appears in the
   search bar, the list is regrouped, the value is in the clipboard, the record opens, ...).
5. *Escape*, a click elsewhere, scrolling or resizing the window closes the menu without action.

## Acceptance criteria

- **CA1:** In *Sales › Orders* (list), right-click on the *Customer* cell of a row with
  customer „Azure Interior” → a menu appears at the cursor position and the browser menu does
  not.
- **CA2:** In the menu of CA1, *Filter on „Azure Interior”* → the search bar shows a facet
  *Customer = Azure Interior* and the list shows only that customer's orders; removing the
  facet restores the list.
- **CA3:** In the menu of CA1, *Exclude „Azure Interior”* → facet *Customer ≠ Azure Interior*;
  no row with that customer remains.
- **CA4:** Right-click on a *Status* (selection) cell → *Filter* gives a facet with the
  displayed label (e.g. *Status = Sales Order*), not the technical key.
- **CA5:** Right-click on an empty cell (e.g. no *Salesperson*) → the entries read
  *Filter on „not set”* / *Exclude „not set”* and give a facet on the field not being set.
- **CA6:** Right-click on a *Order Date* cell → *Filter* keeps the rows of the same day (the
  facet shows the date, without time).
- **CA7:** *Group by Customer* → the list is grouped by *Customer* and the search bar shows the
  group-by facet. For a column that cannot be grouped (non-stored computed field) the entry is
  not shown.
- **CA8:** *Copy value* → the clipboard holds the text displayed in the cell (formatted as on
  screen, e.g. „1,250.00 lei”); a notification *Copied to the clipboard* appears.
- **CA9:** On a many2one cell, *Open Customer* → the partner form opens (breadcrumb back to
  the list); *Copy name* and *Copy ID* put the display name and the database id in the clipboard.
- **CA10:** *Open* opens the row's form like a left click; *Open in new tab* opens it in a new
  browser tab (same behaviour as Ctrl+click in Odoo 20).
- **CA11:** Shift + right-click or Ctrl/Cmd + right-click opens the browser's own menu.
- **CA12:** Right-click inside a cell being edited (editable list, input focused) opens the
  browser's own menu (copy/paste stay available).
- **CA13:** In a one2many / many2many list inside a form, the menu has only *Copy value*,
  *Open* and the many2one section; filter, exclude and group-by are not shown (there is no
  search bar).
- **CA14:** The menu labels are translated after installing the language: Romanian (e.g.
  *Filtrează pe „Azure Interior”*, *Copiază valoarea*), and de, fr, es, it, nl, pl, pt, bg.
- **CA15** (20.0.1.1): Right-click on any cell of a row in a list view with a search bar
  → a section *Actions* with *Duplicate* (if the view allows it), *Archive* or *Unarchive* (if
  the model has an editable *Active* field), *Delete* (if the view allows it), then *Other actions*,
  a submenu with the model's server and window actions from the list's *Actions* menu.
- **CA16:** *Duplicate* → a copy of the clicked record is created and the list reloads with it;
  only the clicked row is copied, even when other rows are selected.
- **CA17:** *Archive* → the standard confirmation dialog; after *Archive* the record leaves the
  list (default *active* filter). On an archived row, *Unarchive* restores it without a dialog.
- **CA18:** *Delete* → the standard confirmation dialog; after *Delete* only the clicked record is
  gone.
- **CA19:** A server action from the menu runs on the clicked record only (`active_id` /
  `active_ids` = that record), then the list reloads.
- **CA20:** With `duplicate="0"` / `delete="0"` on the list, or on a model without *Active*, the
  matching entries are not shown; one2many / many2many lists inside a form have no *Actions*
  section.

## Edge cases

- **Multi-company:** filters and group-by go through the search model, so the active-company
  restriction is unchanged.
- **Grouped list:** right-click on a group header row → no menu (browser menu); on a data row
  inside a group → normal menu.
- **many2many / one2many / binary / HTML / image cells:** no filter/exclude entries (only *Copy
  value* where text is displayed); many2many tags are out of scope for filtering.
- **Monetary / float cells:** filter on the stored value (not the formatted text).
- **Insufficient rights:** filters and group-by only read data the user already sees; opening a
  related record the user cannot read shows the standard access error.
- **Same filter applied twice:** the second facet is merged the same way the standard search
  bar merges identical conditions (no duplicate facet).
- **Clipboard unavailable** (non-HTTPS host, permission refused): *Copy* shows a warning
  notification instead of failing silently.
- **Touch devices:** no right-click; nothing changes (all actions remain in the standard UI).

## Decisions taken

| Decision | Chosen option | Reason |
|---|---|---|
| Views covered | List views only (backend) | The request names the list; kanban/form have other interaction patterns. |
| Module type | Data-only (no Python code) | Nothing needs a server model; this keeps it importable on Odoo Online, like `deltatech_list_view`. |
| Suite | `deltatech` | Generic web UI; `deltatech_list_view` (same renderer) is there. |
| Separate module (D1) | New module `deltatech_widget_context_menu`, not an extension of `deltatech_list_view` | Decided 2026-12-12: `deltatech_list_view` stays free; the menu is priced and installed on demand. |
| Price (D2) | Paid, 30 EUR | Decided 2026-12-12: below every paid right-click module on Odoo Apps for 19/20 (45–90 EUR, none filters, excludes or groups on the clicked value) and in line with the suite's UI modules (12–39 EUR). |
| First version (D3) | Cell + many2one + *Open* / *Open in new tab* (CA1–CA14) | Decided 2026-12-12: the cell menu is the selling point; row actions on data go to the next version. |
| Native menu escape | Shift / Ctrl / Cmd + right-click, and editing inputs | Keeps copy/paste, spell check, „open link in new tab”. |
| x2many lists in forms | Reduced menu (CA13) | There is no search model to filter or group on. |
| Opening in new tab | Reuse `openRecord(record, { newWindow: true })` | Same behaviour as Ctrl+click in Odoo 20; nothing to maintain. |
| Menu placement | Odoo popover (`usePopover`) on a zero-size anchor at the cursor, with the dropdown style | Gets click-away, Escape and viewport clamping from the standard popover. |
| Excluding a date/time day | The day range is negated and rows without a value are kept | Same meaning as *Exclude* on the other types (`!=` keeps empty values in Odoo). |
| Test runner | Hoot tests in `static/tests` only, no `tests/test_js.py` | A Python file would take the module off Odoo Online; same as `deltatech_list_view`, `deltatech_widget_list_tree`. The tests run from `/web/tests?filter=@deltatech_widget_context_menu`. |
| Row actions (20.0.1.1) | Act on the clicked row only, not on the selection; reuse the list's own calls (`duplicateRecords`, `action_archive`, `web_unlink`, the bound actions of the view) and its confirmation dialogs | Requested 2026-12-12 as the planned 20.0.1.1; the clicked row is what the user points at, and the standard dialogs keep the same safety as the *Actions* menu. |
| Where the row actions come from | The list controller passes them to the renderer through the environment | Only the controller knows the view's bound actions and confirmations; x2many lists in forms have no list controller, so they get no *Actions* section (CA20). |
| Icons | Odoo 20 `oi` icons (Material Symbols subset), the same as the list's *Actions* menu for duplicate, archive and delete | Odoo 20 no longer ships Font Awesome; the same icons make the entries recognisable. |
| List actions in a submenu | *Other actions* opens them at the side, on hover or click | A sales order list binds about ten actions: inline, they made the menu longer than the screen. |
| Column groups | The menu acts on the field under the cursor in a column group (e.g. the sale order lines) | Odoo 20 stacks several fields in one cell; the clicked field is the one the user means. |
| Language | Code and docs in English, `i18n/ro.po` | Suite convention for Apps Store modules. |

## Open decisions

None.

## Out of scope

- *Print* reports in the right-click menu (they stay in the list's *Print* menu).
- Right-click menu in kanban, form, calendar, pivot, graph or website views.
- Bulk actions on the current selection from the right-click menu.
- Filtering on many2many / one2many values, „between” or „greater than” filters.
- User-configurable menu entries (adding custom entries per model from the interface).
- Keyboard shortcut to open the menu (e.g. the Menu key / Shift+F10) — proposal for a later version.
- Touch long-press support.
