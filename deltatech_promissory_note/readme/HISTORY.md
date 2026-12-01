## 19.0.1.0.11 (2026-11-30)

- The *Promissory Note Bill* and *Promissory Notes Inventory* reports no longer print an empty
  page: the bill shows the data of each selected note, the inventory lists the selected notes
  with totals per currency.
- Fixed the onchange of the beneficiary: it tested the issuer, so the beneficiary account and
  bank stayed empty. Clearing the issuer or the beneficiary now also clears the bank.
- The search view has the *Not Cashed* filter set by default by the menu action, plus *Cashed*,
  *Cancelled*, type filters and grouping.
- *Set cashed* posts a single notification on the note for all the users of the group (it posted
  one identical message per user); the due date and the amount are formatted with the user's
  language and currency. It also fills *Cashed amount* (the note amount) and *Cashed date*
  (today) when they are empty.
- A cancelled note can be set back to *Not cashed* (the cashed amount and date are cleared).
  *Type* and *Agreement* are read-only once the note is no longer *Not cashed*.
- New field *Company* (multi-company rule). The group is now named *Receives BO notifications*
  (translatable); Romanian translation for the *BO Cashed* subtype; *Cashed amount* is no longer
  labelled "RON" in Romanian, as notes can be in any currency.

## 19.0.1.0.10 (2026-11-30)

- *Set cashed* works on several notes selected at once: the notification is now built
  from each note (it used to fail with *Expected singleton* after the state was already
  written).
- The check on the amount (greater than 0) raises a validation error instead of a user error.

## 19.0.1.0.9 (2026-10-22)

- Listed on Odoo Apps as *Promissory Notes* (was *Promissory Note*). The technical name `deltatech_promissory_note` does not change.

## 19.0.1.0.8 (2026-10-13)

- The tests run again: they had been switched off since the migration to 19.0,
  because the form requires both banks and the tests did not fill them in. They
  now also check the issuer/beneficiary set by the note type, the state changes
  and the notification sent when the last note is cashed.

## 19.0.1.0.7 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.6 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.5 (2026-09-24)

- Romanian translations for the messages recovered in the previous release
  (messages that babel could not extract while the file contained an f-string
  inside `_()`); the `.pot` now lists them too.

## 19.0.1.0.4 (2026-09-24)

- Translatable messages built with f-strings inside `_()` / `self.env._()` now use a
  fixed text with named placeholders. An f-string can never be translated, and
  babel stopped at the first one, dropping every other message of the file from the
  `.pot`: those messages are now exported for translation again.
