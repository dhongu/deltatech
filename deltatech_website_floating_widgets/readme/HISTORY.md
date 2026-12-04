## 20.0.0.0.5 (2026-12-04)

- Migration to Odoo 20: Font Awesome is gone from the website; the icons are Material Symbols
  and Odoo UI brand icons (`<i class="oi" data-icon="..."/>`). The icon keys change and a
  pre-migration script maps the stored Font Awesome values.

## 19.0.0.0.5 (2026-12-03)

- Add the consultant sheet (`FISA_CONSULTANT.md`) with screenshots, the usage guide, the demo GIF and the
  Romanian translation (`i18n/ro.po`); the sheet explains the roles: only *Editor and Designer* can
  manage the widgets, other internal users are read-only.

## 19.0.0.0.4 (2026-12-03)

- Fix: only *Website / Designer* users can create, edit or delete floating widgets. Any internal user
  could change the public widgets (links, phone) through the ORM or RPC; internal users keep read access.

## 19.0.0.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.
