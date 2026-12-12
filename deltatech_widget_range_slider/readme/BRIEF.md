# Brief: deltatech_widget_range_slider

## Request

2026-12-10, from the OpenUI5 vs Odoo 20 catalogue analysis (RangeSlider: "missing / only the
shop price filter", effort S): "Build `deltatech_widget_range_slider`, the equivalent of the
OpenUI5 `sap.m.RangeSlider` control: a slider with two handles for a min–max interval, in a
form or an editable list. The widget sits on the 'from' field (Float or Integer) and binds a
second 'to' field through an option, e.g.
`options="{'end_field': 'x_max', 'min': 0, 'max': 100, 'step': 1}"`. The limits may also come
from other fields of the record. Optional: a single handle (`sap.m.Slider`) when `end_field` is
missing; a range filter in the search panel if cheap. Read mode shows the interval as text; in
edit mode the handles work with the keyboard (arrows) and on touch screens. Validate
from ≤ to."

Odoo 20 source, checked 2026-12-10:

- `website` / `website_sale`: a two-handle `multirange` input, but only as a public
  (website) interaction for the `/shop` price filter and the donation snippet. Nothing in the
  backend field registry.
- `web`: `progressbar`, `gauge`, `float_toggle` and `percentpie` display or cycle a value; none
  is a slider. `daterange` binds a second field through `end_date_field`: the same pattern is
  reused here.
- `deltatech_widget_*` on 20.0 (`step_input`, `grid_table`, `wizard`, `list_tree`, ...): none
  is a slider.

Odoo Apps Store, checked 2026-12-10:

- `cic_dynamic_numeric_range` (Cicindela, 21.29 €, 18.0–20.0): a range slider **below the
  search bar** filtering list / kanban views; not a field widget.
- `web_widget_range_slider` (free, 18.0 only): single-handle slider on a float field.
- `slider_range_widget` (Serpent, 35 €, 17.0 only), `web_slider_widget` (ePillars, free, 10.0).

On 20.0 there is no field widget with two handles bound to two fields of the record.

## Purpose

A min–max pair (temperature range, tolerance, accepted price band, age interval) is entered
today as two separate number inputs: the user does not see the interval, and nothing stops
"from" being greater than "to". With this module a developer puts `widget="range_slider"` on
the "from" field and names the "to" field; the user drags two handles on one track, with the
mouse, a finger or the keyboard, and the handles cannot cross.

## Who operates

- Developer / functional consultant: puts the widget on fields, in XML (view inheritance).
- Any backend user (`base.group_user`) who edits such a field.

## Scope

- Suite and technical name: `deltatech` / `deltatech_widget_range_slider`
- New module.
- `depends`: `web` only (the field registry, the integer / float formatters). The Hoot tests
  run without `web_tour` or `bus`.
- New models: none.
- Standard models extended: none. No standard view is changed.

## Declaring the widget

```xml
<field name="temp_min" widget="range_slider"
       options="{'end_field': 'temp_max', 'min': -20, 'max': 40, 'step': 0.5}"/>
```

| Option | Meaning | Default |
|---|---|---|
| `end_field` | name of the "to" field (same type as the widget's field); without it the slider has one handle | none |
| `min`, `max` | fixed limits of the track | `0` and `100` |
| `min_field`, `max_field` | numeric field of the record that holds the limit | none |
| `step` | the values snap to multiples of the step, counted from the minimum | `1` |
| `digits` | `[precision, scale]` used to display and round the values | the field's digits |
| `show_tooltip` | value tooltip above the handles (since 20.0.1.1.0) | off |
| `editable_tooltip` / `inputs_as_tooltips` | the tooltip is an input (since 20.0.1.1.0) | off |
| `tickmarks`, `tickmarks_labels` | scale under the track, number of labels (since 20.0.1.1.0) | off, automatic |
| `unit` | suffix after the values, e.g. `%` (since 20.0.1.1.0) | none |

## Flow

1. The developer adds the widget to the "from" field of a form or an editable list.
2. The user opens the record: in read mode the field shows the interval as text ("10 – 50").
3. In edit mode the field shows a track with two handles and the interval as text next to it.
4. The user drags a handle (mouse or finger), clicks or taps the track (the nearest handle
   jumps there), or focuses a handle with Tab and uses the arrow keys.
5. The values are written to the two fields; the record is saved as usual.

## Acceptance criteria

- **CA1:** A form with `widget="range_slider"` and `end_field`, in edit mode → the field shows
  a track with two handles (`role="slider"`), placed at the two values, and the text
  "from – to" (e.g. "20 – 60").
- **CA2:** Read mode (readonly field or readonly view) → only the text "20 – 60" is shown, no
  track.
- **CA3:** Dragging the "from" handle with the pointer to 30 % of the track (min 0, max 100,
  step 1) → on release the "from" field holds 30; "to" is unchanged.
- **CA4:** Click / tap on the track closer to the "to" handle → the "to" handle jumps there
  and the "to" field holds the new value.
- **CA5:** Keyboard: focus a handle, ArrowRight / ArrowUp → value + step; ArrowLeft /
  ArrowDown → value − step; PageUp / PageDown → ± 10 steps; Home / End → the lowest / highest
  value the handle may take.
- **CA6:** The handles cannot cross: dragging "from" past "to", or pressing ArrowRight on
  "from" when from = to, leaves from = to; same for "to" towards "from".
- **CA7:** Values snap to the step counted from the minimum, rounded to the field's decimals
  (min 0, step 0.5 → a drop at 12.3 gives 12.5); on an integer field values are whole.
- **CA8:** Limits from fields: with `min_field` / `max_field` the track's ends follow those
  fields of the record; when they change, the track follows. A fixed limit and a field limit
  together → the stricter one. Limits in conflict (min ≥ max) → the track is disabled.
- **CA9:** Without `end_field` the slider has one handle (`sap.m.Slider`) and read mode shows
  the single value.
- **CA10:** Validation: when the record holds from > to (e.g. "to" changed in another input of
  the form), the widget shows the message "From must not be greater than To" (the two field
  labels), the field is marked invalid and the Save button is disabled until it is fixed.
- **CA11:** Editable list: the widget works in a list row (drag and keyboard), the arrow keys
  on a handle do not move to another row, and read mode in the list shows the text.
- **CA12:** Touch / mobile: on a phone-sized touch browser the handles are at least 44 px
  hit targets and a drag with a finger moves the handle (the page does not scroll).

### 20.0.1.1.0: full `sap.m.Slider` coverage

Request (2026-12-10): `sap.m.Slider` (a numeric field with a slider, for a percentage or a
discount) is already covered by the single-handle mode; instead of a new module, add what was
still missing from UI5, for one or two handles.

- **CA13:** `show_tooltip` → a tooltip above each handle shows its formatted value and follows
  the handle (keyboard, drag); it is visible while the slider is hovered, focused or dragged
  (`showAdvancedTooltip`). No tooltip by default.
- **CA14:** `editable_tooltip` (or `inputs_as_tooltips`) → the tooltip is an input. Enter or
  blur applies the typed value: parsed with the user's number format, snapped to the step,
  kept within the limits and the other handle (from ≤ to). Escape restores the value and
  returns to the handle; a text that is not a number is dropped. F2 on a handle focuses its
  input. A read-only handle keeps a plain tooltip. In an editable list, Enter in the input does
  not leave the row.
- **CA15:** `tickmarks` → marks under the rail, one per step while they are ≥ 8 px apart, else
  one every k steps with k dividing the number of steps (even split); labels on the marks,
  thinned out to the track width (the first and last always shown); `tickmarks_labels` = N
  gives N evenly spaced labels. No scale when the limits conflict.
- **CA16:** `unit` → suffix after the values in the text, the tooltips, read mode and
  `aria-valuetext` ("20% – 60%", "10.0 °C"); the unit may be typed in the tooltip input.

## Edge cases

- Empty value: Odoo numeric fields are never empty (an empty value reads as 0), so 0 is
  shown and placed like any other value; a new record starts with both handles at 0 (or at
  the minimum, when 0 is below the track).
- A value outside the track's limits is shown as it is in the text, the handle stays at the
  end of the track; it is not changed until the user moves the handle.
- Limits in conflict (min ≥ max) → the track is disabled, the text still shows the values.
- A limit field at 0 is a limit like any other (numeric fields are never empty); with
  `max_field` at 0 and no lower limit the track is disabled until the limit is set.
- `end_field` not in the view → it is loaded anyway (field dependency, as for `daterange`).
- `readonly` on the "to" field only → the "to" handle cannot be moved; `readonly` on the
  widget's field → read mode for both.
- Multi-company, rights: nothing specific; the widget only writes the two fields the user may
  already write.

## Decisions taken

| Decision | Choice | Reason |
|---|---|---|
| Binding the second field | `end_field` option + `fieldDependencies` | Same pattern as `daterange` (`end_date_field`), no Python. |
| When values are written | on pointer release; each key press writes at once | Writing on every pointer move would send an onchange per pixel. |
| Default track | `min` 0, `max` 100, `step` 1 | Same defaults as `sap.m.RangeSlider`. |
| Text in edit mode | the formatted interval next to the track | The exact value must be visible without a tooltip, also on touch. |
| Input boxes for typing the values | not added | Typing stays possible by putting the "to" field in the view as a normal field; keeps the widget small. |
| Invalid record (from > to) | field marked invalid only once the record is changed or new | Opening an old record that already has from > to must not make it dirty; the message is shown either way. Odoo then disables Save, as for any invalid field. |
| Limit field at 0 | a real limit | Numeric fields are never empty in Odoo; treating 0 as "no limit" would make 0 impossible as a limit (cheap to change). |
| Price | 15 EUR, OPL-1 | Between `step_input` (12 EUR) and `wizard` (29 EUR); deltatech has no pricing config and the model's 100 EUR floor does not fit widgets (presumed). |
| Tooltip visibility (20.0.1.1.0) | on hover, focus or drag, overlaying the content above | As `showAdvancedTooltip`; a permanent tooltip would need extra height on every form. Hidden with opacity only, so that Tab reaches the input. |
| Scale labels (20.0.1.1.0) | numbers without the unit | Keeps the labels short, so that more of them fit; the unit is in the text next to the track. |
| Search panel range filter | not done | Not cheap (search model, facets, domain building) and `cic_dynamic_numeric_range` covers it on 20.0. |

## Open decisions

None.

## Out of scope

- A range filter in the search panel / under the search bar (idea for a later version, see
  the competition above).
- Monetary fields and date ranges (dates have Odoo's `daterange`).
- Dragging the whole interval at once (moving both handles together).
- Kanban cards.
