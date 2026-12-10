No configuration is needed: the **Grid** and **Frozen columns** buttons show on every list view
that uses the standard list type.

For the developer or the consultant: a list view whose arch has `js_class="grid_table"` opens in
grid mode for the users who did not choose otherwise:

```xml
<list js_class="grid_table">
    <field name="name"/>
    <field name="amount_total" sum="Total"/>
</list>
```
