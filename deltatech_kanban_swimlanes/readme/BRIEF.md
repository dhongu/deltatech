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
2. In the search panel, under **Group By**, the user checks first the lane field (e.g.
   *Salesperson*), then the column field (e.g. *Stage*). The search bar shows the facet
   *Salesperson > Stage*.
3. The board becomes one swimlane per salesperson; inside each swimlane the columns are still
   the stages.
4. Each swimlane header shows the value (with its avatar for users, partners and employees), the
   number of records and, if the kanban has a progress bar sum, the total. Clicking the header
   folds or unfolds the swimlane.
5. Cards move between columns of the same swimlane by drag and drop, and the "+" of a column
   quick-creates a card with both values (swimlane and column) preset.
6. Removing the facet (or unchecking the lane field) brings back the standard kanban. The
   two-level grouping can be saved as a favourite like any search.

## Acceptance criteria

- **CA1:** A kanban grouped by two fields from the standard "Group By" menu shows one swimlane
  per value of the first field, each with the columns of the second field, and the facet
  *first > second* in the search bar.
- **CA2:** A kanban grouped by one field, or not grouped, is the standard Odoo kanban.
- **CA3:** Each swimlane header shows the lane value and its record count; clicking it folds
  the swimlane (its cards are hidden) and clicking again unfolds it.
- **CA4:** Dragging a card to another column in its swimlane writes the column field and leaves
  the lane field unchanged.
- **CA5:** Quick-creating a card from a column of a swimlane presets both the column and the
  lane value.
- **CA6:** Removing the grouping facet restores the default group-by and the standard kanban.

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
| Where it applies | Every kanban view: the kanban renderer of each registered kanban view is wrapped from JavaScript | The request is "any model". Apps such as CRM and Project copy the kanban view templates, so a template extension would not reach them; the renderer wrapper does. |
| Columns inside lanes | Opened on the server, like the columns of a normal kanban (context flag read by `_open_groups`) | Odoo opens only the first group level by itself; without it every column inside a lane would start folded. |
| How lanes are chosen | The standard two-level "Group By" of the search panel; no button of its own | Decided with the user after the first demo: two clicks in Group By are enough and every user already knows that menu. Favourites, facets and the URL keep working with no extra storage. |
| Rendering | One standard kanban renderer per lane | Cards, drag and drop, quick create and record menus stay exactly as in Odoo (and in apps that extend the renderer). |
| Cross-lane drag and drop | Not supported | Each lane is its own renderer; moving between lanes changes a second field and is rarely what a drag means. |

## Open decisions

None.

## Out of scope

- Dragging a card from one swimlane to another.
- Swimlanes in one2many kanbans inside forms and on mobile.
- Lanes on date or many2many fields are drawn like Odoo groups them, without avatar; they are
  not tested.
- Per-lane progress bars and per-lane column folding.
