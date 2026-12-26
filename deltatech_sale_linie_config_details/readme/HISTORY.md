# Changelog

## 19.0.1.1.0 (2026-12-26)

- New in the deltatech suite on 19.0. The technical name is the one already used
  in customer projects.
- The field `config_details` is JSON instead of text. When a database with the older module is updated, the text is
  converted first (a JSON text, or the text of a Python list), so no details are lost.
- Details are never evaluated as code, and every text is escaped in the popup.
- The **Details** button is an icon in its own column at the end of the line, shown only on lines with details; the
  popup is a compact table.
