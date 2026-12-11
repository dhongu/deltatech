Field widget `log_view` for `fields.Json`, showing a structured message log
(import results, checks, background jobs) instead of a flat text block.

Features
========

- Level icons and colors: ℹ️ info, ✅ success, ⚠️ warning, ❌ error, 🐞 debug
- Colored or bold parts inside one message, monospace codes
- Highlighted document numbers; when a record is given, a click opens its form
- Counters per level that filter the list (like the OpenUI5 MessagePopover)
- Entries grouped under a title, with collapsible details (e.g. a traceback)
- "Copy" button for the whole log as plain text
- No raw HTML is rendered, so the content cannot inject markup
- Python helper `LogBuilder` with `to_json()`, `to_text()` and `to_html()` (chatter)
