## 19.0.0.1.12 (2026-12-22)

- Two configurations of the same model on the same repository wrote the same CSV file, so
  the second one overwrote the first. The first configuration keeps `data/<model>.csv`; the
  others write `data/<model>-<id>.csv`. The name is stored in the new **Export File** field at
  the first successful export, so deleting another configuration does not change it.
- **Actions > Export CSV** in the list showed no notification. It now shows the same
  notification as the form, and both the form and the list are reloaded after the export.
- An error on one repository (missing `__manifest__.py`) rolled back the chatter and
  **Last Export** of the repositories already pushed. The CSV files are now generated before
  the first push (a configuration without records or fields stops the export, nothing is
  pushed), and a write error on one repository is written in the chatter of its
  configurations while the other repositories are still exported.
- The **Model Name** field had the same label as **Model**, which logged a warning at load.
- The temporary clone is closed after the export, so no `git` child process is left behind.
- Choosing a model no longer replaces a name typed by the user.
- A new repository defaults to the **HTTPS** credential type, the only one that works.
- Removed the unused **Export CSV** button inside the form sheet.

## 19.0.0.1.11 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.0.1.10 (2026-12-06)

- Description corrected after the code where it differed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.0.1.9 (2026-11-03)

- Description and banner rewritten after the code: the export is CSV only (no XML),
  only HTTPS with a token works for Git, and the menus are under
  Settings > Technical > Transport. The unused SSH and Local Path fields are listed under Limitations.

## 19.0.0.1.8 (2026-10-17)

- Many2one and Many2many fields were exported with a plain `field` header while the
  values were external IDs, so the target database looked them up by name and failed
  or picked the wrong record. Relational columns now use the `field/id` header, and
  related records without an external ID get a stable `__export__` one instead of a
  database-specific `model,id` value.
- A push rejected by the remote (for example because the branch had advanced) was
  reported as a success and the export date was updated. The push result is now
  checked: the chatter shows the failure, the notification warns about the failed
  repositories, and the export date is set only for the configurations that reached
  the repository.

## 19.0.0.1.7 (2026-10-02)

- Security: every internal user could read and change the Git repositories, including
  the token/password and SSH key, and run exports with them. The repository and export
  configuration models, and the credential fields, are now reserved to Settings
  administrators (`base.group_system`); the export checks it on the server too.
  **Behavior change:** non-administrator users lose access to the Transport menus.
- Security: the public `write_csv_and_update_manifest()` accepted any `repo_root` and a
  module code such as `../outside`, so it could write files anywhere on the server.
  The repository helpers are now private (`_clone_to_temp`, `_write_csv_and_update_manifest`,
  `_commit_and_push`), the module code may contain only letters, digits and underscores,
  the target path (symlinks resolved) must stay inside the clone, and the module manifest
  is checked before anything is written.

## 19.0.0.1.6 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.0.1.5 (2026-09-23)

- `except: pass` blocks replaced with `contextlib.suppress` for the same exceptions;
  behavior is unchanged. The test tear-downs use the same pattern.
