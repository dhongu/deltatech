## 19.0.1.0.8 (2026-12-24)

- Fix CUSTOMRATE-003: the custom rate and the rate in the invoice header no longer diverge.
  Setting the header rate (refresh button, rate picker, manual edit, import/RPC) clears the
  custom rate; before, the amounts followed the header rate while the custom rate was still
  shown, and the invoice could be posted like that. When both rates are sent together, the
  custom rate is used.

## 19.0.1.0.7 (2026-12-24)

- Fix CUSTOMRATE-002: the custom currency rate is accepted only on invoices. On a journal
  entry it was saved (through import/RPC) without being applied to the company-currency
  amounts; it is now rejected, and journal entry lines always use the official rate.
  A reversal copies the custom rate only from invoices.
  The field is hidden on journal entries in the form.
- Consultant sheet with screenshots (RO) and `readme/USAGE.md` with screenshots (EN).
## 19.0.1.0.6 (2026-12-16)

- Description: the module is not intended for Romanian companies, where invoices are recorded at the BNR rate (OMFP 1802/2014, point 319).
- Help text on the field and consultant sheet corrected accordingly: Art. 290 of the Fiscal Code is no longer presented as the rule for the invoice rate.

## 19.0.1.0.5 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.4 (2026-11-11)

- Tests no longer require `l10n_ro` (the module only depends on `account`), so they run in CI instead of being skipped. Coverage of the module goes from about 58% to about 96%.

## 19.0.1.0.3 (2026-10-22)

- Listed on Odoo Apps as *Custom Invoice Exchange Rate* (was *Edit Currency Rate*). The technical name `deltatech_account_edit_currency_rate` does not change.

## 19.0.1.0.2 (2026-10-09)

- Fix CUSTOMRATE-001: the custom currency rate is applied server side. On invoices it now
  drives the native invoice currency rate, so a create/write through RPC, import or ORM
  recomputes the line rates, the company-currency balances and the taxes, exactly as the
  form does. Clearing it restores the official rate. It can no longer be changed on a posted
  entry (read-only in the form, blocked on write).
- The custom rate is no longer copied when an invoice is duplicated; a reversal (credit
  note) keeps the rate of the original document, so it is regularized with the same
  amounts in company currency.
- Help text on the field: only a rate allowed by Art. 290 of the Fiscal Code.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
