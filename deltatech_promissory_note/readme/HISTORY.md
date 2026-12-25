## 20.0.1.0.10 (2026-12-25)

Port of 19.0.1.0.10 and 19.0.1.0.11 (dhongu/deltatech#4384):

- New field *Company* and multi-company restriction: a user sees only the notes of the allowed companies. The
  upgrade fills the company of the existing notes from the linked invoice, else from the company that is the
  beneficiary (customer note) or the issuer (vendor note), else with the main company. Check the notes
  without an invoice if you have several companies.
- The *Promissory Note Bill* and *Promissory Notes Inventory* reports no longer print an empty
  page: the bill shows the data of each selected note, the inventory lists the selected notes
  with totals per currency.
- The search view has the *Not Cashed* filter set by default by the menu action, plus *Cashed*,
  *Cancelled*, type filters and grouping.
- *Set Cashed* fills *Cashed Amount* (the note amount) and *Cashed Date* (today) when they are empty.
  In the notification, the due date and the amount are formatted with the user's language and the
  currency; only the group users with access to the company of the note receive it.
- A cancelled note can be set back to *Not Cashed* (the cashed amount and date are cleared).
  *Type* and *Agreement* are read-only once the note is no longer *Not Cashed*.
- The check on the amount (greater than 0) raises a validation error instead of a user error.
- The group is now named *Receives BO notifications* (translatable); Romanian translation for the *BO
  Cashed* subtype; *Cashed Amount* is no longer labelled "RON" in Romanian.

## 20.0.1.0.9 (2026-11-04)

- Migration to Odoo 20.0: `res.bank` is gone, so the issuer and beneficiary banks become text fields
  (`bank_issuer`, `bank_beneficiary`) filled from the bank name of the partner's account; the pre-
  migration script copies the bank names of existing notes. Access rights in
  `security/ir.access.csv`.
- The beneficiary bank account is filled even before the issuer is chosen, and the bank name is
  cleared with the account when the new partner has none.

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
