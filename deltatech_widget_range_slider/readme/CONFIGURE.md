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

- The fields named in `end_field`, `min_field` and `max_field` are loaded even when they are
  not in the view. Put the "to" field in the view as well only if users should also type it.
- When a fixed limit and a field limit are both set, the stricter one is used. A limit field
  at 0 is a limit (Odoo numeric fields are never empty).
- When the limits conflict (minimum ≥ maximum) the track is disabled.
- `readonly` on the widget's field shows the interval as text; a read-only "to" field keeps
  its handle still.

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
