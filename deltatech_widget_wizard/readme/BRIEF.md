# Brief: deltatech_widget_wizard

## Request

2026-12-10, from the OpenUI5 1.154 vs Odoo 20 catalogue analysis: "Build a new Odoo 20 module,
`deltatech_widget_wizard`, that turns backend wizards (`TransientModel` form dialogs) into
step-by-step assistants, modelled on the OpenUI5 `sap.m.Wizard` control."

On the Odoo Apps Store (19.0, checked 2026-12-10) the multi-step offer covers only website forms
(EWall Multistep Form Snippet, Modvanta Form Builder); "stepper" there means a numeric +/- field.
No module turns backend wizards into steps, so demand is unproven and the module must be shown on
a real wizard.

## Purpose

Long wizards show every field at once and the user only finds out what is missing when pressing
the confirm button. With this module a developer marks the wizard form as a step wizard in XML
and the user goes through numbered steps, each checked before moving on, ending with a summary
of what will be done before the original confirm button.

## Who operates

- Developer / functional consultant: declares the steps in the wizard view (XML only).
- Any backend user (`base.group_user`) who opens such a wizard: goes through the steps.

## Scope

- Suite and technical name: `deltatech` / `deltatech_widget_wizard`
- New module.
- `depends`: `web` (the form view, compiler and notebook it extends; `base` comes with it and
  holds the demo wizard `base.language.export`) `web_tour` and `bus` (the tour test of CA11 and the
  test asset bundle, which needs the bus websocket worker; both are auto-installed with `web` on
  every database, but CI installs without auto-install modules).
- New models: none.
- Standard models extended: `base` (abstract) gets one RPC method, `step_wizard_validate`, which
  runs the optional per-step Python check on a transient record. No fields are added.

## Declaring the steps

```xml
<form js_class="step_wizard">
    <notebook>
        <page string="Language" name="lang">...</page>
        <page string="Scope" name="scope" step_validate="_step_validate_scope">...</page>
    </notebook>
    <footer>
        <button name="action_confirm" type="object" string="Confirm" class="btn-primary"/>
        <button special="cancel"/>
    </footer>
</form>
```

- `js_class="step_wizard"` on the form switches the view on.
- Each visible `<page>` of the first notebook is a step; its `string` is the step title and its
  `invisible` modifier hides the step.
- `step_validate="<method>"` on a page (optional) names a Python method of the wizard model that
  is called when leaving that step. The name must start with `_step_validate_`.
- `step_summary="0"` on the notebook turns off the summary step.

## Flow

1. The user opens a wizard declared as above (a `target="new"` action).
2. The dialog shows the progress bar with numbered steps and only the first step's fields; the
   footer shows *Next* and the original *Cancel* button.
3. The user fills the step and presses *Next*. Required fields of the step are checked in the
   browser, then the step's Python method, if any.
4. The user moves on through the steps; *Back* returns to the previous one without checks; a
   step already visited can be reached by clicking it on the progress bar.
5. The last step is the summary: field label and value for every step, read-only.
6. Only on the summary step the original footer buttons appear (e.g. *Export*); the user confirms.

## Acceptance criteria

- **CA1:** Opening a form with `js_class="step_wizard"` and a notebook with 2 pages, in a
  dialog → a progress bar with 3 numbered items is shown (2 pages + Summary), the first one
  marked current, and only the fields of the first page are visible.
- **CA2:** On the first step → the footer shows *Next*, no *Back*, the original *Cancel*, and the
  original confirm button (`type="object"`) is not shown.
- **CA3:** With an empty required field on the current step, pressing *Next* → the step does not
  change, the field is marked invalid and a notification names it; a required field of a later
  step is not marked.
- **CA4:** With the step filled, pressing *Next* → the second step becomes current, the first one
  is marked done (check icon) and *Back* appears; *Back* returns to step 1 keeping the values.
- **CA5:** A page with `step_validate="_step_validate_x"` → on *Next*, the method runs on the
  wizard values; if it raises a `UserError`/`ValidationError` the error is shown and the step
  does not change; if it returns, the next step is shown.
- **CA6:** `step_wizard_validate` refuses a method whose name does not start with
  `_step_validate_`, and refuses non-transient models (`AccessError`).
- **CA7:** On the last step → a summary lists, per step, the label and the displayed value of each
  visible field, and the original footer buttons (e.g. *Export*) are shown instead of *Next*.
- **CA8:** `step_summary="0"` on the notebook → no summary step; the original buttons are shown on
  the last page.
- **CA9:** When no page is visible (e.g. the wizard moved to its result state) → no progress bar,
  no *Back*/*Next*; the form and footer behave as without the module.
- **CA10:** On a small screen (mobile, the dialog opens full screen) → the progress bar collapses to
  "Step n of m · Title" with a progress line; *Back*/*Next* stay in the footer.
- **CA11 (demo):** Settings → Translations → Import / Export → Export Translation (developer
  mode) opens in 3 steps (Language & format, What to export, Summary); with *Model* chosen and no
  model, *Next* on step 2 is refused; an invalid domain is refused by the step's Python check;
  exporting from the summary step produces the file as before.

## Edge cases

- Form opened outside a dialog (full page): steps still work; the footer is not shown by Odoo
  there, so Back/Next are shown under the notebook.
- Notebooks inside x2many sub-views are not steps (only the first top-level notebook).
- Page visibility changes while filling (a page becomes invisible) → the step list follows; if
  the current step disappears, the first visible step becomes current.
- Python validation on a new (unsaved) wizard: values are sent, the method runs on a
  `new()` record, nothing is written.
- Insufficient rights: the RPC runs with the user's rights; a non-transient model is refused.

## Decisions taken

| Decision | Choice | Reason |
|---|---|---|
| Suite | `deltatech` | Asked (2026-12-10): generic backend widget, next to the other `deltatech_widget_*`. |
| Price | 29 EUR, OPL-1 | Asked (2026-12-10). |
| Step syntax | `js_class="step_wizard"` + notebook pages | Asked (2026-12-10). Existing Odoo idiom; without the module the wizard degrades to plain tabs. |
| Demo | `base.language.export` (Export Translation) | Asked: a standard wizard from `base`, no new dependency. It has two phases (`choose`/`get`), so it also shows CA9. |
| Python check naming | prefix `_step_validate_` | Private methods are not callable over RPC; the prefix limits the dispatcher to methods written for it. |
| Python check transport | values sent with the call, method run on `new()` | Saving the wizard on each step would trigger required-field checks of later steps. |
| Summary content | field label + formatted value, per step | Same values the user typed, no extra configuration. |
| Original buttons | `special="cancel"` always visible, the others only on the last step | Cancel must always be possible; confirm only after the summary. |
| Progress bar click | only on steps already reached (kept by step, not by position) | Like `sap.m.Wizard`: forward only through validation. A forward jump checks every step left behind and stops on the first one that fails. |
| Mobile | compact progress when the UI is small (dialog full screen) | Odoo 20 opens dialogs full screen on small screens, not as a bottom sheet (corrected after the Mentor review, 2026-12-10). |

## Open decisions

None.

## Out of scope

- Branching steps (`sap.m.Wizard` "branching"): step visibility through `invisible` covers it.
- Website / portal forms (the Apps Store offer already covers them).
- Converting existing wizards of other suites: they get the module by a view inheritance in their
  own module, later, once the demand is confirmed.
- Persisting the current step across reloads.
