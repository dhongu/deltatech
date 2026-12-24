This module allows Odoo administrators to export a selective set of file attachments as a
single ZIP archive. By providing a domain filter on the `ir.attachment` model, you can precisely
choose which files to include — for example, only attachments of a specific MIME type, linked
to specific records, or stored on a particular field.

**✨ Key features:**

- Export attachments filtered by any Odoo domain expression (MIME type, related model, field name, etc.).
- All matching files are bundled into a single downloadable ZIP archive.
- Works with every attachment storage: files kept in the filestore and files stored in the
  database (`ir_attachment.location = db`) are both exported.
- Filestore files keep their internal storage path (`store_fname`) in the ZIP, making it
  suitable for off-system backups or migration scenarios; database-stored files are placed
  under `db/<id>_<name>`.
- The result screen shows how many attachments were exported and how many URL attachments were
  skipped, and lists the attachments whose content could not be read (for example, a file lost
  from the filestore), so an incomplete backup never goes unnoticed.

**📝 Example domains:**

- `[("mimetype","not in",["image/png","image/jpeg","application/pdf"])]` — export all
  attachments that are not common images or PDFs.
- `[("res_model","not ilike","product"),("res_model","!=","export.attachment"),("res_field","like","%")]`
  — export attachments linked to fields (not products or the wizard itself).
