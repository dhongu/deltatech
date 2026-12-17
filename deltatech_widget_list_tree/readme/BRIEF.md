# Brief: deltatech_widget_list_tree

## Request

> „Da, Tree Table” — 10.12.2026, after the OpenUI5 vs Odoo 20 analysis
> (https://claude.ai/artifact/6iPEDGNwVN379itSaCUXjF): the main list view shown as a tree,
> generic on any model with a parent field (product categories, locations, cost centres, …),
> with collapsible nodes and totals per node. Inspired by `sap.ui.table.TreeTable` (OpenUI5).

## Purpose

Odoo shows hierarchical records (product categories, stock locations, analytic plans,
departments) as a flat list where the hierarchy only shows in the full name. Odoo 20 indents
the chart of accounts and nothing else, and nothing can be folded. With this module the user
opens the usual list, sees the top level, unfolds a branch and reads, on each node, the
total of its whole subtree, without losing editing, selection or actions of the list.

## Who operates

Any internal user who opens a list of a hierarchical model; no new group. The developer or
consultant decides on which list views the tree is offered.

## Scope

- Suite and technical name: `deltatech` / `deltatech_widget_list_tree`
- New module
- `depends`: `web` only (the view is generic; the tests use their own mock models, so no
  business dependency is added).
- New models: none
- Standard models extended: none. The module has no Python code, like the other `deltatech`
  list modules, so it can be imported on Odoo Online. Child counts and subtree totals come from
  the standard `formatted_read_group` and `web_search_read` calls, run as the user.

## Flow

1. The user opens the list of a hierarchical model and turns on the “Tree” button next to the view switcher buttons
   (or opens a list view declared with `js_class="list_tree"`, which starts as a tree).
2. The list shows the top-level records; a row with children has an arrow and the number of
   children.
3. The user clicks the arrow: the children appear under the row, indented one level.
4. The user clicks the arrow again: the branch folds, with all its open descendants.
5. In the columns with a `sum`, every node with children shows the total of its whole subtree.
6. The user types in the search and sees the matching records inside their branches.
7. The user groups by a field or sorts by a column: sorting orders the siblings inside each
   branch; grouping turns the list back into the standard flat grouped list.

## Acceptance criteria

- **CA1:** On a tree list of product categories with no filter, only the categories without a
  parent are shown; a category with children (e.g. “Materials”) has an arrow and the count of its
  direct children.
- **CA2:** A click on the arrow of a node shows its direct children right under it, indented
  one level more; a click on a child's arrow shows the next level.
- **CA3:** A second click on an open node hides all its descendants, also the ones opened
  below it; opening it again shows only the direct children.
- **CA4:** A row without children has no arrow; a click on the row (outside the arrow) opens
  the record form, as in a normal list.
- **CA5:** For a stored numeric column with `sum` in the arch, the cell of a node with children
  shows the total of the node and all its descendants, also the ones not loaded yet; the list
  footer keeps the standard total of the visible rows.
- **CA6:** Sorting by a column orders the siblings inside each branch; children always stay
  under their parent.
- **CA7:** Grouping by any field shows the standard grouped list with no arrows or
  indentation; removing the grouping brings the tree back with the same branches open.
- **CA8:** With a search filter, the matching records are shown with all their ancestors,
  branches open down to them; ancestors that do not match the filter are shown muted.
- **CA9:** Selecting rows and running an action (archive, export, delete) works on the selected
  rows only, as in a normal list; editing a cell inline saves as in a normal list.
- **CA10:** On the list of a hierarchical model (one with a parent field) the control panel shows a
  “Tree” button right after the view switcher buttons; turning it on shows CA1, turning it off shows
  the standard list. On a list of a model without a parent field the button is not shown and the
  list works unchanged.
- **CA11:** Subtree totals and child counts respect the user's record rules and companies: a
  record the user cannot read is neither counted nor summed.
- **CA12:** A list view declared with `js_class="list_tree"` opens directly as a tree.

## Edge cases

- Multi-company: the ORM applies the company rules (CA11); a node whose parent belongs to
  another company is shown as a top-level node.
- Archived records: follow the list's own `active` filter; an archived parent hides its
  children unless “Archived” is in the search.
- Many children: an open node loads all its children; the pager pages only the top level.
- Many matches with a search: above 500 matching records the branches are not opened
  automatically; the matches and their ancestors stay in the tree and the user opens them.
- Moving a record to another parent (inline edit of the parent column): the record takes its
  new place at the next reload of the list (a sort, a search, opening or closing a node).
- Model without `_parent_store` (no `parent_path`): ancestors are found level by level and
  totals go through `child_of`; slower on large trees.
- Insufficient rights: every call runs as the user; no `sudo`.
- Lists that already have their own view type (a `js_class` of another module, e.g. the project
  task list) keep their behaviour and show no tree button; a developer can give such a model a list
  view with `js_class="list_tree"` (noted 10.12.2026, while making the consultant sheet).

## Decisions taken

| Decision | Chosen variant | Reason |
|---|---|---|
| How children are loaded | On demand, one request per open level | Large trees (locations, categories) cannot be loaded whole. |
| Which totals | Stored fields with `sum` in the list arch, summed over the subtree on the server | Odoo convention for list totals; non-stored fields cannot be aggregated by the ORM. |
| Grouping | Falls back to the standard grouped list | A tree inside groups would mix two hierarchies. |
| Sorting | Orders siblings inside each branch | Keeps the tree readable, as in OpenUI5 TreeTable. |
| Parent field | `parent_id` when it points to the same model; otherwise, on a model with `parent_path`, its only many2one to the same model (e.g. `location_id` of stock locations); another field through the action context key `list_tree_parent_field` | No Python code, so `_parent_name` cannot be read; most hierarchical models use `parent_id`, and `parent_path` marks the others. Changed 10.12.2026: the stock locations were not recognised. |
| What counts as a search filter | Every facet of the search bar except the grouping, the default filters included | The user sees the same facets; a filter hiding a parent must not hide its matching children. |
| No Python code | Data-only module | Same as `deltatech_web_side_panel`: installable on Odoo Online. |
| Paging | The pager counts the top-level rows; children are loaded per node | A page never cuts a branch in two. |
| Suite | `deltatech` | Next to the other list UI modules (`deltatech_list_view`, `deltatech_web_side_panel`); answered 10.12.2026. |
| Price and licence | 15 EUR, OPL-1 | Answered 10.12.2026 (first free, LGPL-3; changed the same day to paid, 10–15 EUR asked): top of the range, because one generic module covers every hierarchical list, where the narrower Apps Store modules cost 9 EUR per model (Duong) or 42.52 EUR for one2many only (Init). |
| Where the tree appears | “Tree” toggle button right after the view switcher buttons on every list of a hierarchical model, plus `js_class="list_tree"` to start as a tree | Answered 10.12.2026; placement next to the view switcher asked 10.12.2026 (Odoo's own “List” button already stands for the flat list). |
| Tree with a search filter | Matches shown with all their ancestors, branches open, ancestors not matching shown muted | Answered 10.12.2026. |
| Built on | Odoo's own list view (`listView` + `RelationalModel`), not a new view type | Keeps editing, selection, actions, optional columns and export. |

## Open decisions

None.

## Out of scope

- Moving records by drag & drop between branches (proposal for a next version).
- Tree inside one2many fields in forms (Init's module covers it).
- Totals of non-stored computed fields.
- Kanban or pivot as a tree.
- Opening all levels at once (“Expand all”), proposal for a next version.
