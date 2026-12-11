## 19.0.1.0.0 (2026-12-11)

- First version: `log_view` widget for Json fields and the `LogBuilder` helper.
- Messages keep normal text; the level shows through the icon, a colored left bar and, for
  errors and warnings, a tinted background. The `colored_text` option colors the whole message.
- `icon_set` option with three sets: `circles` (default, 🔴🟠🟢🔵⚪), `symbols` and `fa`.
- Colors use the Odoo CSS variables, so the log follows the dark theme.
