# Brief: deltatech_kanban_swimlanes

## Request

"Kanban with swimlanes": a kanban view grouped on two axes, for example stage × salesperson or
stage × priority. Odoo does not do it natively; it should work on any model (tasks, tickets,
CRM).

## Purpose

A board where each row (swimlane) is one value of a field — a salesperson, a team, a priority —
and each row keeps the usual kanban columns. Team leads see at a glance who is overloaded and
where each person's work is stuck, without switching filters.

## Users

Anyone who already uses a kanban view: salespeople, project managers, helpdesk agents. No
configuration and no access rights of its own.

## Scope

- **Model:** none (one small override of the generic `_open_groups` on `base`). **Depends on:**
  `web`, plus `web_tour` and `bus` for the tour test (both auto-installed with `web` in every
  database, so they add nothing for the customer) — the module is generic and touches no business app.
- Any grouped kanban view (not one2many kanbans inside forms).

## Flow

1. The user opens any kanban view grouped by a field (stages, by default).
2. The **Swimlanes** button at the right of the search bar lists the fields the search view offers in
   "Group By" (many2one and selection). The user picks one, e.g. *Salesperson*.
3. The board becomes one swimlane per salesperson; inside each swimlane the columns are still
   the stages. The search bar shows the facet *Salesperson > Stage*.
4. Each swimlane header shows the value (with its avatar for users, partners and employees), the
   number of records and, if the kanban has a progress bar sum, the total. Clicking the header
   folds or unfolds the swimlane.
5. Cards move between columns of the same swimlane by drag and drop, and the "+" of a column
   quick-creates a card with both values (swimlane and column) preset.
6. "No swimlanes" in the same menu, or removing the facet, brings back the standard kanban.
   Grouping by two fields from the standard "Group By" menu gives the same board, and it can be
   saved as a favourite.

## Acceptance criteria

- **CA1:** On a kanban grouped by one field, the search bar has a **Swimlanes** button listing
  the many2one and selection "Group By" options of the search view, except the column field.
- **CA2:** Picking a field sets the search group-by to *[lane field, column field]* in one step
  and the board shows one swimlane per value of the lane field, each with the columns of the
  column field.
- **CA3:** Each swimlane header shows the lane value and its record count; clicking it folds
  the swimlane (its cards are hidden) and clicking again unfolds it.
- **CA4:** Dragging a card to another column in its swimlane writes the column field and leaves
  the lane field unchanged.
- **CA5:** Quick-creating a card from a column of a swimlane presets both the column and the
  lane value.
- **CA6:** "No swimlanes" restores the group-by to the column field alone and the standard
  kanban.
- **CA7:** A kanban grouped by two fields from the standard "Group By" menu is drawn as
  swimlanes too; a kanban grouped by one field or not grouped is unchanged.

## Edge cases

- Lanes and columns come from the same `web_read_group`: a column field with `group_expand`
  (stages) shows every stage in every lane; otherwise each lane shows only its non-empty
  columns.
- Records without a value form the lane "None", like any Odoo group.
- The "New" button opens the form instead of quick-creating in the first column, since in
  swimlane mode the first group is a lane, not a column.
- Column creation ("+ Stage") is hidden inside swimlanes: a new column would appear in one lane
  only.
- Progress bars are not drawn in the columns of swimlanes; the lane header shows the sum
  instead.

## Decisions taken

| Decision | Chosen option | Reason |
|---|---|---|
| Where it applies | Every kanban view: the kanban renderer of each registered kanban view is wrapped from JavaScript, and the button lives in the search bar | The request is "any model". Apps such as CRM and Project copy the kanban view and control panel templates, so a template extension would not reach them; the renderer wrapper and the search bar do. |
| Columns inside lanes | Opened on the server, like the columns of a normal kanban (context flag read by `_open_groups`) | Odoo opens only the first group level by itself; without it every column inside a lane would start folded. |
| How lanes are chosen | Two-level group-by of the search model; the Swimlanes button only sets it | Favourites, facets and the URL keep working with no extra storage. |
| Rendering | One standard kanban renderer per lane | Cards, drag and drop, quick create and record menus stay exactly as in Odoo (and in apps that extend the renderer). |
| Fields offered | The many2one/selection "Group By" options of the search view | The view designer already chose meaningful groupings; the list stays short. |
| Cross-lane drag and drop | Not supported | Each lane is its own renderer; moving between lanes changes a second field and is rarely what a drag means. |

## Open decisions

None.

## Out of scope

- Dragging a card from one swimlane to another.
- Swimlanes in one2many kanbans inside forms and on mobile.
- Lanes on date fields with intervals or on many2many fields.
- Per-lane progress bars and per-lane column folding.
