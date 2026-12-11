## 20.0.1.0.0 (2026-12-11)

- Port to Odoo 20: Owl 3 `useProps` and `proxy` in the field component, `t-out` in the template.

## 19.0.1.0.0 (2026-12-11)

- First version: `log_view` widget for Json fields and the `LogBuilder` helper.
- Messages keep normal text; the level shows through the icon, a colored left bar and, for
  errors and warnings, a tinted background. The `colored_text` option colors the whole message.
- `icon_set` option with three sets: `circles` (default, 🔴🟠🟢🔵⚪), `symbols` and `fa`.
- Level counters are rounded chips tinted with the level color; a hidden level turns flat with a struck-through count.
- Colors use the Odoo CSS variables, so the log follows the dark theme.
