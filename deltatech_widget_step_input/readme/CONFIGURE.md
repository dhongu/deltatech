Put the widget on an integer or float field, in a new view or by inheriting one:

```xml
<field name="quantity" widget="step_input"
       options="{'step': 1, 'min': 0, 'max_field': 'product_uom_qty', 'uom_field': 'uom_id'}"/>
```

| Option | Meaning | Default |
|---|---|---|
| `step` | amount added or removed per press | `1` |
| `min`, `max` | fixed bounds | none |
| `min_field`, `max_field` | numeric field of the record holding the bound | none |
| `digits` | `[precision, scale]` used to round and display the value | the field's digits |
| `uom_field` | many2one field of the record whose name is shown after the value | none |

- Fields named in `min_field`, `max_field` and `uom_field` must be present in the view
  (they can be `column_invisible="1"` in a list or `invisible="1"` in a form).
- When a fixed bound and a field bound are both set, the stricter one is used. An empty
  bound field means no bound.
- `readonly`, `required` and `invisible` work as on any field.

Example: order line quantity on the sale order form, in a custom module depending on `sale`:

```xml
<record id="view_order_form_step_input" model="ir.ui.view">
    <field name="name">sale.order.form.step.input</field>
    <field name="model">sale.order</field>
    <field name="inherit_id" ref="sale.view_order_form"/>
    <field name="arch" type="xml">
        <xpath expr="//field[@name='order_line']/list//field[@name='product_uom_qty']" position="attributes">
            <attribute name="widget">step_input</attribute>
            <attribute name="options">{'min': 0}</attribute>
        </xpath>
    </field>
</record>
```
