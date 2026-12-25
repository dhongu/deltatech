## 20.0.1.1.5 (2026-12-25)

- Only expenses paid by the employee (**Paid By** = Employee) can be taken into an expenses
  deduction. Expenses paid by the company (**Paid By** = Company Card) are no longer offered by the
  wizard and are refused on import: they stay on the standard Expenses flow, which records the
  company payment, instead of being settled from the employee's cash advance (EXPHR-002).
- Importing an HR expense into a deduction in a foreign currency no longer reads the amount in the
  company currency as if it were foreign currency (100 EUR was imported as 500 EUR). The line amount is
  now in the deduction currency: the document amount when the currencies match, the company-currency
  value for a deduction in the company currency, otherwise converted at the rate of the expense date.

## 20.0.1.1.4 (2026-12-08)

Forward-port of 19.0.1.1.3.

- Interface texts (button, wizard, server action, error messages, field helps and the
  banner on the expense form) are written in English in the source, with the Romanian
  texts moved to `i18n/ro.po`; users in other languages no longer see Romanian.
  The `.pot` template is added so the module can be translated.

## 20.0.1.1.3 (2026-10-20)

- The import test with a VAT-on-top tax runs again: `deltatech_expenses`
  20.0.3.4.0 brings the gross line amount from 19.0, so imported expenses keep
  their total with VAT included.

## 19.0.1.1.2 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.1.1 (2026-10-07)

- Apps Store page in English (it was in Romanian): what the module does, with a Usage section,
  and the Romanian translation in its own tab (`readme/*.ro.md`), since the module is meant for
  companies in Romania. Summary in English; support address.

## 19.0.1.1.0 (2026-10-01)

- Imported expenses keep their total with VAT included as the line amount,
  matching the new rule of `deltatech_expenses` (the amount is always gross).
- The screenshot test writes only its own captures (03, 04) into this module.

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.1 (2026-09-23)

- Overrides that call `super()` without returning its result now pass it on
  (pylint-odoo `missing-return`). The parent methods return `None` today, so the
  behavior is unchanged.
