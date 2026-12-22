# Brief: deltatech_crm_pipeline_flow

## Request

> „Pipeline Flow CRM” — chosen on 2026-12-21 from the proposal: a Sankey diagram showing how
> opportunities flow between CRM stages, with the width of each flow equal to the number or the
> value of the opportunities; it shows where opportunities are lost and where they are won;
> filters on period, salesperson and sales team; a click on a flow opens its opportunities;
> available under CRM > Reporting.

## Purpose

Sales managers see in the standard CRM reports how many opportunities sit in each stage today,
but not how they got there: which stage they skipped, where they went back, and in which stage
the lost ones were abandoned. With this module they open one screen that draws the whole path of
a cohort of opportunities as a Sankey diagram and drill down from any flow to the opportunities
behind it.

## Who operates

Salespeople and sales managers (`sales_team.group_sale_salesman` and above), the same users who
see CRM > Reporting. Record rules apply: a salesperson with "own documents only" sees only the
flows of their own opportunities.

## Scope

- Suite and technical name: `deltatech`, `deltatech_crm_pipeline_flow`
- New module or extension of: new module
- `depends`:
  - `crm`: the opportunities, the stages and the reporting menu and search view.
- New models: none.
- Extended standard models:
  - `ir.ui.view`: new view type `pipeline_flow` (selection value, arch validation, icon).
  - `ir.actions.act_window.view`: new `view_mode` value `pipeline_flow`.
  - `crm.lead`: model method `get_pipeline_flow(domain)` that rebuilds every opportunity's path
    from the stage tracking values (`mail.tracking.value` on `stage_id`). No new fields.

## Flow

1. The user opens CRM > Reporting > Pipeline Flow.
2. The screen opens with the filters "Opportunities" and "Created: this year" and shows the
   diagram: a "Created" source on the left, one column per stage in stage order, and in the
   last column the won stage(s) on top and "Lost" at the bottom.
3. The user changes the filters in the standard search bar (salesperson, sales team, creation
   period, any other filter or favourite) and the diagram redraws.
4. The user switches between "Count" and "Value" (expected revenue) with the buttons next to the
   search bar; the flows change width without a new search.
5. The user hovers a flow and reads in the tooltip: from → to, the number of opportunities,
   their value and the share of the source stage.
6. The user clicks a flow (or a stage) and gets the list of the opportunities behind it.

## Acceptance criteria

- **CA1:** After installation, CRM > Reporting has a "Pipeline Flow" menu that opens a
  `pipeline_flow` view of `crm.lead` with the "Opportunities" and this year's creation-date
  filters active.
- **CA2:** For an opportunity created in stage A and moved A → B → C (won), the diagram has the
  flows Created → A, A → B and B → C, each counting that opportunity once.
- **CA3:** A lost opportunity (archived by "Lost") last seen in stage B adds a flow B → Lost,
  even though the default filters do not include archived records; an archived opportunity that
  is not lost is not shown.
- **CA4:** An opportunity moved back (C → B) produces a flow C → B marked as backward, drawn as
  a dashed arc above the stages, not as a forward ribbon.
- **CA5:** In "Value" mode every flow's width is the sum of the expected revenue of its
  opportunities; in "Count" mode it is their number. The header shows the totals: opportunities,
  won, lost and still open, with count, value and share.
- **CA6:** Filtering by salesperson (or any other filter in the search bar) keeps only the paths
  of the matching opportunities; a salesperson restricted to their own documents sees only theirs.
- **CA7:** Clicking a flow opens the list of exactly the opportunities that followed it, lost
  ones included.
- **CA8:** With no matching opportunities, the view shows the standard empty-state help instead
  of an empty diagram.

## Edge cases

- Multi-company: the search runs with the user's allowed companies, like every view; values are
  summed in the expected-revenue field as stored (company currency) and shown in the currency of
  the current company.
- An opportunity without any stage tracking (created in a stage and never moved) gets the path
  Created → its current stage.
- A stage deleted after the opportunity passed through it is skipped in the path.
- A stage change that was not tracked (e.g. a direct import) is caught by appending the current
  stage when it differs from the last tracked one.
- Repeated moves A → B → A → B count each transition; the stage size is the larger of its
  forward inflow and outflow.
- If the user adds an explicit "Active"/"Archived" filter, that filter wins over the default
  inclusion of lost opportunities.

## Decisions taken

| Decision | Chosen option | Reason |
|---|---|---|
| Diagram as a new view type, not a client action | `pipeline_flow` view type, registered like `web_hierarchy` | Reuses the native search bar: filters, group-free favourites, period options and saved searches with no extra code. |
| Period semantics | Cohort by the search domain (default: creation date) | A Sankey reads correctly only when each opportunity is followed end-to-end; the period is just another filter in the search view. |
| Search view | `crm.crm_opportunity_report_view_search` (the one of Pipeline Analysis) | It already has salesperson, sales team, creation/closing date and won/lost filters. |
| Lost opportunities | Included by default (archived + `won_status = lost`) unless the domain filters on `active` | Without them the diagram cannot show where the pipeline leaks, which is the point of the module. |
| Layout | Stages in columns by sequence; won stages and Lost share the last column | Matches the order salespeople see in the kanban; lost flows "drain" toward one node at the bottom. |
| Backward moves | Dashed arcs above the stages | Keeps the Sankey acyclic and still shows rework. |
| Drawing | Hand-written SVG in OWL, no new JS library | Chart.js in Odoo has no Sankey; a 2-column-of-numbers layout is small enough to compute directly. |
| Count/Value switch | Client-side, both values returned by one call | Switching is instant and needs no new query. |
| Menu | New entry under CRM > Reporting; the standard Pipeline action is left unchanged | Lowest-risk placement; easy to add the view to other actions later. |

## Open decisions

None.

## Out of scope

- Grouping the diagram by salesperson or team (one Sankey per group); the search bar groups are
  ignored.
- Time-in-stage durations and velocity metrics on the flows.
- Leads (type "lead") conversion flow before they become opportunities.
- Exporting the diagram as an image or PDF.
- Adding the view to the standard CRM pipeline action's view switcher.
