## 20.0.1.1.1 (2026-12-26)

- Fixed: `readonly` set in the view on the "to" field, as a fixed value or an expression, now
  keeps its handle still. The "to" value is still saved when the field is not in the view.
- Port of 19.0.1.1.1.

## 20.0.1.1.0 (2026-12-10)

- Value tooltip above the handles (`show_tooltip`), with one or two handles; with
  `editable_tooltip` (alias `inputs_as_tooltips`) the tooltip is an input: Enter or leaving the
  input applies the typed value, snapped to the step and kept within the track and the other
  handle; Escape cancels; F2 on a handle moves to its input.
- Tick marks under the track (`tickmarks`), at least 8 px apart and split evenly when the
  number of steps allows it, with labels
  thinned out to the width of the field, or a given number of labels (`tickmarks_labels`).
- `unit` option: a suffix such as `%` after the values, in the text, the tooltips and read mode.

## 20.0.1.0.0 (2026-12-10)

- First version: `range_slider` widget for integer and float fields (two handles bound to a
  "from" and a "to" field, or one handle; fixed limits or limits from record fields; step;
  mouse, keyboard and touch; from ≤ to validation), in forms and editable lists.
