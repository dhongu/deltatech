The module has no screens of its own: the bar appears on the fields of the modules that use it.

**On a backend form**

1. Add a computed `fields.Json` to the model. Its value is a dictionary:

   ```python
   usage = fields.Json(compute="_compute_usage")

   def _compute_usage(self):
       for record in self:
           record.usage = {
               "value": 64.5,                     # current value
               "thresholds": [                    # ascending
                   {"value": 60, "label": "60:00"},
                   {"value": 70, "label": "70:00"},
               ],
               "max": 84,                         # optional: end of the scale
               "colors": ["#0e7a5f", "#f0b72f", "#e8661a"],  # optional: one per zone
               "tooltip": "64:30 / 60:00 / 70:00",           # optional
           }
   ```

   Without `max`, the scale ends 20% past the last threshold, or just past the value when the value
   is higher. A false value draws nothing.

2. Show the field with the widget:

   ```xml
   <field name="usage" widget="threshold_bar" nolabel="1" colspan="2"/>
   ```

   Add `options="{'show_labels': false}"` to draw the thresholds as lines on the bar, without
   labels.

**On a portal or website page**

Call the QWeb template with the same dictionary in the `bar_data` attribute (add
`show_labels="False"` for the plain lines):

```xml
<t t-call="deltatech_widget_threshold_bar.threshold_bar" bar_data="record.usage"/>
```

The stylesheet is loaded on the website as well, so the bar looks the same in both places.
