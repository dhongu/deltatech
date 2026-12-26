Threshold Bar Widget draws a progress bar split into colored zones by thresholds: hours included
in a subscription, then a tolerance, then the part over the limit; a budget with a warning level;
the capacity of a shelf. One look tells whether the value is still in the green zone or has crossed
a threshold.

It is a building block for other modules. It adds no menus and no fields of its own; a module puts
the bar on its own field.

**Features**

- `threshold_bar` widget for **Json** fields in backend forms: tinted zones between the thresholds,
  the filled part up to the current value, threshold marks with labels, a tooltip with the exact
  figures.
- The part past the last threshold is hatched, so going over the limit stands out.
- One color per zone, set by the field value; without colors the bar uses green, yellow, orange.
- `show_labels` option: without labels the thresholds become thin lines on the bar, for narrow
  places.
- `deltatech_widget_threshold_bar.threshold_bar` QWeb template with the same bar for portal and
  website pages, where backend widgets do not run.
- No Python code: works on Odoo Online too.

**Scope**

The widget only draws. The module that uses it computes the value, the thresholds and the colors,
and decides who sees the field.
