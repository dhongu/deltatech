Put the widget on the "from" field (integer or float), in a new view or by inheriting one,
and name the "to" field with `end_field`:

```xml
<field name="temp_min" widget="range_slider"
       options="{'end_field': 'temp_max', 'min': -20, 'max': 40, 'step': 0.5}"/>
```

| Option | Meaning | Default |
|---|---|---|
| `end_field` | the "to" field, of the same type; without it the slider has a single handle | none |
| `min`, `max` | fixed limits of the track | `0` and `100` |
| `min_field`, `max_field` | numeric field of the record holding the limit | none |
| `step` | the values snap to multiples of the step, counted from the minimum | `1` |
| `digits` | `[precision, scale]` used to display and round the values | the field's digits |
| `show_tooltip` | shows the value above each handle while the slider is hovered, focused or dragged | off |
| `editable_tooltip` | the tooltip is an input where the value can be typed (alias `inputs_as_tooltips`); shown even without `show_tooltip` | off |
| `tickmarks` | tick marks under the track, with labels thinned out to the field's width | off |
| `tickmarks_labels` | number of labels on the scale (at least 2), instead of the automatic thinning | automatic |
| `unit` | suffix after the values, e.g. `%` or `°C` | none |

- The fields named in `end_field`, `min_field` and `max_field` are loaded even when they are
  not in the view. Put the "to" field in the view as well only if users should also type it.
- When a fixed limit and a field limit are both set, the stricter one is used. A limit field
  at 0 is a limit (Odoo numeric fields are never empty).
- When the limits conflict (minimum ≥ maximum) the track is disabled.
- `readonly` on the widget's field shows the interval as text. A "to" field that is read-only
  on the model or in the view (also by an expression, e.g. `readonly="state != 'draft'"`)
  keeps its handle still.
- A hidden "to" field does not reliably lock the handle: to lock it, keep the field visible or
  set `readonly` on the widget's field.
- Typed values (`editable_tooltip`) follow the same rules as the handles: they snap to the
  step, stay within the limits, and "from" cannot pass "to". A text that is not a number is
  dropped and the previous value comes back.
- Tick marks are at least 8 px apart: with many steps there is one mark every few steps,
  chosen so that the marks split the track evenly when the number of steps allows it
  (otherwise the last interval is shorter).

Example: a maximum discount in percent, with a single handle, a tooltip to type the exact
value and a scale of seven labels (0, 5, ..., 30):

```xml
<field name="x_max_discount" widget="range_slider"
       options="{'min': 0, 'max': 30, 'step': 0.5, 'unit': '%',
                 'editable_tooltip': True, 'tickmarks': True, 'tickmarks_labels': 7}"/>
```

Example: an accepted temperature range on a product, in a custom module that adds the two
fields:

```xml
<record id="product_template_form_temperature" model="ir.ui.view">
    <field name="name">product.template.form.temperature</field>
    <field name="model">product.template</field>
    <field name="inherit_id" ref="product.product_template_form_view"/>
    <field name="arch" type="xml">
        <field name="categ_id" position="after">
            <field name="x_temp_min" string="Storage temperature" widget="range_slider"
                   options="{'end_field': 'x_temp_max', 'min': -30, 'max': 30, 'step': 1}"/>
        </field>
    </field>
</record>
```
