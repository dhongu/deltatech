## 20.0.1.0.6 (2027-01-01)

- At installation, the existing companies get the default SMS templates. The options were on without a template,
  which is required, so the **Settings** could not be saved.
- Existing databases: an SMS option that is on without a template is turned off. It sent nothing, and the settings
  can be saved again. To send the SMS, turn the option on and choose its template.

## 20.0.1.0.5 (2026-12-24)

- An order confirmed online (signature or payment) gets one SMS, the confirmation one, instead of two. The
  post SMS is sent when the confirmation SMS is off or has no template.
- The SMS options are shown in **Settings** also without the *Sales* app (`sale_management`).

## 20.0.1.0.4 (2026-12-06)

- Migration to 20.0. The SMS options are in the *Quotations & Orders* block of the Sales settings.
- No SMS is sent while modules are being installed (demo orders confirmed during installation
  blocked the installation on the IAP account lookup).

## 19.0.1.0.4 (2026-12-06)

- Description corrected after the code where it differed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.3 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
