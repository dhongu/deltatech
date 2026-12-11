## 20.0.1.1.2 (2026-12-12)

- The *Copy* button shows only the clipboard icon (the label stays as tooltip and accessible name), so the toolbar takes less room on small screens.
- Phones (under 576 px): the level counters, the *Copy* button and the *Details* caret have a 44 px touch target, without making the rows taller.
- The details (traceback) wrap long unbroken strings such as file paths instead of being cut at the edge of the box.

## 20.0.1.1.1 (2026-12-11)

- The module is declared `Mature`: `deltatech_saga`, which is `Production/Stable`, depends on it for the import and export messages, and a module cannot depend on a less mature one.

## 20.0.1.1.0 (2026-12-11)

- New `max_height` option: a long log scrolls inside the field (e.g. `options="{'max_height': '400px'}"`), with the level counters and the Copy button staying visible above the messages. Without it the log is as tall as its content.

## 20.0.1.0.0 (2026-12-11)

- Port to Odoo 20: Owl 3 `useProps` and `proxy` in the field component, `t-out` in the template.

## 19.0.1.0.0 (2026-12-11)

- First version: `log_view` widget for Json fields and the `LogBuilder` helper.
- Messages keep normal text; the level shows through the icon, a colored left bar and, for
  errors and warnings, a tinted background. The `colored_text` option colors the whole message.
- `icon_set` option with three sets: `circles` (default, 🔴🟠🟢🔵⚪), `symbols` and `fa`.
- Level counters are rounded chips tinted with the level color; a hidden level turns flat with a struck-through count.
- Colors use the Odoo CSS variables, so the log follows the dark theme.
