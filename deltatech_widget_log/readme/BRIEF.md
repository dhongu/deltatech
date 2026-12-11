# Brief: deltatech_widget_log

**Suite:** deltatech. **Language of docs:** EN. **Depends:** `web` only.

## Need
Import and check results (e.g. the UBL purchase import) are shown as an Html block built by
hand. A reusable widget should show a log with level icons, colored/highlighted parts,
document links, level filters and collapsible details, inspired by OpenUI5 MessageStrip,
MessageView and MessagePopover.

## Acceptance criteria
- CA1: a log built with `LogBuilder` keeps level, text and styled segments in order. (test)
- CA2: `doc(record)` carries model and res_id, and in the form view a click opens the record. (test; the click: manual)
- CA3: unknown level/style or a wrong number of arguments raises `ValueError`; `%%` is a literal. (test)
- CA4: `to_text()` gives emoji plus indented details. (test)
- CA5: `to_html()` escapes the text. (test)
- CA6: `has_problems` is true only with warnings or errors. (test)
- CA7: in the form, a click on a level counter hides/shows that level's entries. (JS unit test partial)
- CA8: an entry with details shows a caret that expands the details. (manual)
- CA9: `to_html()` colors only errors and warnings; `colored=True` colors every level. (test)
- CA11: `icon_set` (`circles`, `symbols`, `fa`) changes the icons of the counters and of every message in the widget, and the emoji of `to_text()`/`to_html()` (`fa` falls back to `circles`); an unknown set in Python raises `ValueError`. (test; widget: manual)
- CA12: with `options="{'max_height': '400px'}"` a log taller than that scrolls inside the field, the counters and Copy stay visible, and changing a level filter returns the list to the top; without the option the log is as tall as its content; an invalid value is ignored. (manual)
- CA10: with `options="{'colored_text': True}"` the whole message takes the color of its level. (manual)

## Decisions taken
- Storage is a structured `Json` ({version, entries}): filters and links need structure; Html cannot offer them safely.
- Rendered with OWL, never `t-raw`: no XSS.
- Design: text stays normal; the level shows through the icon, a colored left bar and, for errors and warnings, a tinted background. Whole-message color is opt-in (`colored_text`) because long logs turn into a wall of color. Colors use the Odoo CSS variables (`--danger`, `--danger-bg-subtle`...), so they follow the dark theme.
- Icon sets are three fixed ones, chosen per field; no per-company or per-user setting in v1.
- `max_height` is opt-in (default: no limit) so existing views keep their behavior.
- Name `deltatech_widget_log`, like the other `deltatech_widget_*` modules, in the deltatech suite.
- The module has a Python helper, so it is not Odoo Online compatible (unlike the other pure-JS widgets).

## Out of scope (v1)
- Live streaming through the bus; a persistent log history model.
- Migrating `deltatech_account_ubl_import` to the widget (separate PR).
