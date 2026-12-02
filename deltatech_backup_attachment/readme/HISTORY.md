## 19.0.1.0.4 (2026-12-02)

- Fix: attachments stored in the database (`ir_attachment.location = db`) are now included in the archive; their content is read through the native `raw` field, whatever the storage backend. Database-stored files are written under `db/<id>_<name>`, filestore files keep their hashed path.
- Fix: the wizard failed with `TypeError: 'module' object is not callable` on every export (wrong `safe_eval` import for Odoo 19).
- The result screen shows how many attachments were exported, how many URL attachments were skipped and lists the attachments whose content could not be read, instead of silently omitting them.

## 19.0.1.0.3 (2026-10-11)

- Docs: emoji symbols added to the bold headings of the module description, for a uniform look on the Odoo Apps page. No code change.

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
