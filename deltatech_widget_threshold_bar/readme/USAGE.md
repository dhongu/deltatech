The module has no screens of its own: the bar appears on the fields of the modules that use it.

**On a backend form**

1. Add `deltatech_widget_threshold_bar` to the `depends` of your module. Then add a computed `fields.Json` to the model. Its value is a dictionary:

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

Without `max`, the scale ends 20% past the last threshold or 5% past the value, whichever is higher. A false value draws nothing.

2. Show the field with the widget:

```xml
<field name="usage" widget="threshold_bar" nolabel="1" colspan="2"/>
```

Add `options="{'show_labels': false}"` to draw the thresholds as lines on the bar, without labels.

**How to read the bar**

The pictures show three demo fields on a contact.

- The value is below the first threshold: only the first zone is filled. The third bar has no
  labels, only thin lines.

  ![Contact form with three bars, all filled only in the green zone: Support hours with the marks 60:00 and 70:00, Project budget with the marks 8000 and 10000, Storage places with thin lines and no labels](static/description/en/01_zona_verde.png)

- The value is between two thresholds: the second zone starts to fill. Here, 64:30 hours are used
  and 60:00 are included.

  ![Support hours at 64:30: the green zone is full up to 60:00 and the yellow part starts after it](static/description/en/02_intre_praguri.png)

- The value is past the last threshold: the part over it is hatched.

  ![Support hours at 78:15: the green and yellow zones are full and the part after 70:00 is orange and hatched](static/description/en/03_peste_ultimul_prag.png)

Point at the bar to read the exact figures, if the value has a `tooltip`.

**On a portal or website page**

Call the QWeb template with the same dictionary in the `bar_data` attribute (add
`show_labels="False"` for the plain lines):

```xml
<t t-call="deltatech_widget_threshold_bar.threshold_bar" bar_data="record.usage"/>
```

The stylesheet is loaded on the website as well, so the bar looks the same in both places.

![My account page on the portal with a card, Support hours this month, that shows the same bar at 64:30](static/description/en/04_pagina_portal.png)
