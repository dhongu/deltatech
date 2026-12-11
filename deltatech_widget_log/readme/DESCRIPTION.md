Field widget `log_view` for `fields.Json`, showing a structured message log
(import results, checks, background jobs) instead of a flat text block.

Features
========

- Level icons and a colored bar per level: ⚪ debug, 🔵 info, 🟢 success, 🟠 warning, 🔴 error; errors and warnings also get a tinted background
- Bold or colored parts inside one message, monospace codes
- Three icon sets (`icon_set` option): colored circles (default), symbols, or the Odoo icon font
- Optional `colored_text`: the whole message takes the color of its level
- Optional `max_height`: a long log scrolls inside the field, with the counters always visible
- Follows the light and the dark theme
- Highlighted document numbers; when a record is given, a click opens its form (marked with ↗)
- Counters per level that filter the list (like the OpenUI5 MessagePopover)
- Entries grouped under a title, with collapsible details (e.g. a traceback)
- Icon button (tooltip "Copy") that copies the whole log as plain text
- No raw HTML is rendered, so the content cannot inject markup
- Python helper `LogBuilder` with `to_json()`, `to_text()` and `to_html()` (chatter)
