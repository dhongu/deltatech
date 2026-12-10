# Brief: deltatech_widget_step_input

## Request

2026-12-10, from the OpenUI5 1.154 vs Odoo 20 catalogue analysis: "Build a new Odoo 20 module,
`deltatech_widget_step_input`, with a field widget (`fields` registry) for `integer` and `float`,
modelled on the OpenUI5 `sap.m.StepInput` control: a numeric field with − / + buttons on either
side, useful for quantities on tablets and phones."

Odoo Apps Store, checked 2026-12-10:

- `codeerts_numeric_step` (CODEerts, free, 19.0 and 20.0): − / + buttons in **forms only**
  (lists are left as they are), step / min / max, all fields or chosen ones.
- `oe_web_number_stepper` (Odoo Engineering, 25.13 €, 12.0–19.0, no 20.0): forms and editable
  lists, bounds, press-and-hold with acceleration, keyboard shortcuts, unit hint; depends on
  `oe_ai_job_base`.
- `rom_stepper_widget` (Ruby on Mind, 1.72 €, 18.0–19.0): integer fields only.
- `bng_stepper_widget` (BGN, free, 18.0 only): integer / float / monetary, list / form / kanban.

On 20.0 only the forms-only module exists. None takes the bounds from other fields of the
record (e.g. the demand of a stock move) or shows the record's unit of measure.

## Purpose

Typing quantities on a tablet or phone is slow: the user taps the field, waits for the
keyboard, deletes the old value and types the new one. With this module a developer puts
`widget="step_input"` on an integer or float field and the user changes the value with large
− / + buttons, in a form or in an editable list, within the bounds set in the view or by other
fields of the record. Typing stays possible.

## Who operates

- Developer / functional consultant: puts the widget on fields, in XML (view inheritance).
- Any backend user (`base.group_user`) who edits such a field.

## Scope

- Suite and technical name: `deltatech` / `deltatech_widget_step_input`
- New module.
- `depends`: `web` only (the field registry and the integer / float parsers and formatters it
  reuses). The Hoot tests run without `web_tour` or `bus` (checked on a database installed with
  `--skip-auto-install`, as in CI).
- New models: none.
- Standard models extended: none. No standard view is changed.

## Declaring the widget

```xml
<field name="quantity" widget="step_input"
       options="{'step': 1, 'min': 0, 'max_field': 'product_uom_qty', 'uom_field': 'uom_id'}"/>
```

| Option | Meaning | Default |
|---|---|---|
| `step` | amount added / removed per press | `1` |
| `min`, `max` | fixed bounds | none |
| `min_field`, `max_field` | name of a numeric field of the record that holds the bound (must be in the view) | none |
| `digits` | `[precision, scale]` used to round and display the value | the field's digits (`0` for integer) |
| `uom_field` | name of a many2one field of the record (must be in the view) whose name is shown after the value | none |

When both `min` and `min_field` are set, the stricter bound wins (the larger minimum, the smaller
maximum). An empty bound field (`False`) means no bound.

## Flow

1. The user opens a form or an editable list where a field has `widget="step_input"`.
2. The field shows the value, aligned as a standard numeric field, and the unit of measure when
   `uom_field` is set.
3. The user taps or clicks the field: − and + appear on either side of the value.
4. The user presses + (or −): the value changes by one step, rounded to the field precision.
5. The user keeps the button pressed: after a short delay the step repeats until the button is
   released or a bound is reached.
6. At a bound the matching button is disabled.
7. The user can still tap the value and type a number; a typed value outside the bounds is
   brought back to the nearest bound.
8. The record is saved as usual (form save, list row leave); when the field loses the focus the
   buttons disappear.

## Acceptance criteria

- **CA1:** An editable integer field with `widget="step_input"` in a form → without the focus only
  the input is shown, aligned as a standard numeric field (not centred); once the input has the
  focus, a − button is shown before it and a + button after it.
- **CA2:** Value 3, `step` not set → pressing + shows 4; pressing − twice shows 2; the record
  value follows (saved value 2).
- **CA3:** Float field with 2 digits, `step` 0.1, value 0.2 → pressing + three times shows 0.50
  (no floating-point leftovers such as 0.5000000001).
- **CA4:** `min` 0 and value 0 → − is disabled; `max` 5 and value 5 → + is disabled; pressing −
  at 1 gives 0 and disables −.
- **CA5:** `max_field` pointing to another field of the record with value 2, value 1 → + gives 2
  and disables +; changing the bound field to 4 enables + again.
- **CA6:** Keeping + pressed → after the repeat delay the value increases several times; it stops
  when the button is released, and at the bound.
- **CA7:** Typing 9 in the input with `max` 5 → after leaving the input the value is 5. Typing a
  value inside the bounds keeps it.
- **CA8:** With the input focused, ArrowUp / ArrowDown and the mouse wheel do not change the
  value; PageUp / PageDown change it by one step.
- **CA9:** A readonly field (view `readonly="1"` or readonly record) → only the formatted value
  (and unit) is shown, no buttons.
- **CA10:** A field with `required="1"` carries the standard required marker; typing a value
  that is not a number (e.g. "abc") and saving → the field is marked invalid and the record is
  not saved, as with a standard numeric field. (An empty numeric input is read as 0 by Odoo, so
  "required and empty" does not occur once the user has edited the field.)
- **CA11:** `uom_field` set → the name of the unit (e.g. "Units") is shown after the value, in
  edit and in readonly mode.
- **CA12:** In an editable list → the buttons are shown in the edited row, pressing + changes the
  row value, and leaving the row saves it.
- **CA13:** On a small screen (mobile) or a touch device, with the field focused → each button is at
  least 44 px wide and 44 px high.

## Edge cases

- Empty value (`False`) and + → the value becomes `step` (or the minimum, when larger); − → the
  value becomes the minimum, or `-step` when there is no minimum.
- Value already outside the bounds (e.g. the bound field changed) → it is shown as it is; the
  button that would move it further away is disabled, the other one brings it to the bound.
- `min` greater than `max` → both buttons are disabled; typing is not clamped.
- Pressing a button while the typed value is not yet committed → the typed value is committed
  first, then the step is applied to it.
- Holding a button on a touch screen → no text selection or context menu appears.
- Multi-company, access rights: nothing specific; the field follows the standard readonly /
  access rules.

## Decisions taken

| Decision | Choice | Reason |
|---|---|---|
| Suite | `deltatech` | Asked (2026-12-10): next to the other `deltatech_widget_*`. |
| Price | 12 EUR, OPL-1 | Asked (2026-12-10). |
| Demo on real fields | only in tests (no `sale` dependency, no standard view changed) | Asked (2026-12-10). USAGE shows the XML snippet for sale order lines. |
| Widget name | `step_input` | Like the OpenUI5 control; short in XML. |
| Typed value outside bounds | clamped to the bound | `sap.m.StepInput` only marks it in error; in Odoo an invalid field blocks the save of the row, a clamp is cheaper for the user. |
| Arrow keys and wheel | no effect | Arrow keys change a value by accident while the user only means to move; a text input (not `type="number"`) keeps the wheel from changing the value. PageUp / PageDown step instead. |
| Buttons and Tab | buttons out of the Tab order (`tabindex="-1"`) | Tab must go from field to field in lists, as without the widget; PageUp / PageDown give keyboard stepping. Same as `sap.m.StepInput`. |
| Repeat on hold | 400 ms delay, then every 100 ms, no acceleration | Enough for quantities; acceleration overshoots small bounds. |
| Buttons shown only while the field has the focus | `:focus-within` on the widget; a press on a button or around the input keeps the focus | Asked (2026-12-10, after the first screenshots): forms and lists stay as without the module until a field is edited. |
| Value alignment | as the standard numeric field (left in forms, right in lists) | Asked (2026-12-10): no centring. |
| Touch size | 44 px buttons when the UI is small or the device has touch | WCAG 2.5.5 target size; desktop lists keep compact buttons. |
| Field types | `integer` and `float` | Monetary values are not stepped. |

## Open decisions

None.

## Out of scope

- Monetary fields, kanban cards.
- Applying the widget to standard views (each project does it by view inheritance).
- A setting that puts the widget on every numeric field.
- Larger steps (Shift / PageUp × n), acceleration on hold.
- Showing a "value out of range" state instead of clamping.
