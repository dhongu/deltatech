## 19.0.0.0.14 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

# 19.0.0.0.13 (2026-12-03)

- Neutralizing the database now needs the *Confirm Neutralization* checkbox; without it the settings are not saved and the neutralization scripts are not run.
- The *Uninstall* link of the module kanban card is shown only for installed modules, as on the form (#4090).

# 19.0.0.0.12 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

# 19.0.0.0.11

- Own module icon, instead of the generic gears it had.

# Changelog

## 19.0.0.0.10 (2026-09-25)

- Add: notification banner for `database_news_notification`, a second config
  parameter shown as a styled info banner (independent of the existing
  `database_notification_banner`).

## 19.0.0.0.9 (2026-08-15)

- Fix: added the missing `base_setup` dependency. The settings view inherits
  `base_setup.res_config_settings_view_form`, so installing the module on a
  database without `base_setup` failed with `External ID not found`.
