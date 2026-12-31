Add a `fields.Json` field to the model and use the widget in the view:

```xml
<field name="log" widget="log_view" nolabel="1" readonly="1"/>
```

Fill it from Python:

```python
from odoo.addons.deltatech_widget_log.tools import LogBuilder, bold, code, doc

log = LogBuilder()
log.info("Vendor: %s (%s)", bold(partner.name), code(partner.vat), group="Header")
log.success("Receipt updated: %s", doc(picking))      # click opens the picking
log.error("Bill not created: %s", str(e), details=traceback_text)
record.log = log.to_json()
record.message_post(body=log.to_html())
```

Levels: `debug`, `info`, `success`, `warning`, `error`. Segment helpers: `bold`, `muted`, `code`,
`doc` and `color(text, level)`.

To color the whole message with the color of its level, use the `colored_text` option:

```xml
<field name="log" widget="log_view" options="{'colored_text': True}" nolabel="1" readonly="1"/>
```

`log.to_html(colored=True)` does the same for the chatter.

A long log makes the form taller. With the `max_height` option the messages scroll inside the field, while the level counters and the Copy button stay visible above them. It takes a CSS length in `px`, `rem`, `em`, `vh` or `%`; anything else is ignored.

```xml
<field name="log" widget="log_view" options="{'max_height': '400px'}" nolabel="1" readonly="1"/>
```

The level icons come in three sets, chosen with the `icon_set` option:

- `circles` (default): 🔴 🟠 🟢 🔵 ⚪
- `symbols`: ❌ ⚠️ ✅ ℹ️ 🐞, with different shapes (easier without color vision)
- `fa`: Odoo UI font icons colored by level (the `oi` font that replaced FontAwesome in Odoo 20), drawn by the widget only

```xml
<field name="log" widget="log_view" options="{'icon_set': 'symbols'}" nolabel="1" readonly="1"/>
```

`to_text(icon_set=...)` and `to_html(icon_set=...)` take the same value (`fa` falls back to `circles`).
