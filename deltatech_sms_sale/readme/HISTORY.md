## 19.0.1.0.9 (2027-01-01)

- At installation, the existing companies get the default SMS templates. The options were on without a template,
  which is required, so the **Settings** could not be saved.
- Existing databases: an SMS option that is on without a template is turned off. It sent nothing, and the settings
  can be saved again. To send the SMS, turn the option on and choose its template.

## 19.0.1.0.8 (2026-12-23)

- An order confirmed online (signature or payment) gets one SMS, the confirmation one, instead of two. The
  post SMS is sent when the confirmation SMS is off or has no template.
- The SMS options are shown in **Settings** also without the *Sales* app (`sale_management`).

## 19.0.1.0.7 (2026-12-23)

- A Sales Administrator can read the SMS templates of other documents again; the restriction to sales order templates applies only to create, edit and delete.
- Existing databases: templates still holding the old `${...}` syntax (seen in the Romanian text, sent to the customer as code) are rewritten with `{{ ... }}`.
- The default texts no longer begin with an empty line and write "no." instead of "n°"; fixed the typo in the Romanian name of the confirmation template.

## 19.0.1.0.6 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.5 (2026-12-07)

- The order SMS are queued in the order transaction and sent by the SMS queue after the commit, no longer sent directly: a rolled-back confirmation sends no SMS and a retried one does not send it twice.
- Each SMS (order received, order confirmed) is queued at most once per order; a duplicated order gets its own.
- No SMS is queued when the template is not set.

## 19.0.1.0.4 (2026-12-06)

- Description corrected after the code where it differed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.3 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
