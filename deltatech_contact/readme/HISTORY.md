## 20.0.1.4.16 (2026-12-25)

Port of 19.0.1.4.16 – 19.0.1.4.18 (#4360, #4428).

- The system parameter `contact.get_name_only` had no effect (it overrode a method
  that no longer exists). With the parameter set, a contact of type *Contact* is
  shown with the person's name only.
- CNP: the century and gender follow the first digit (1–8); a typed CNP is never
  rewritten; non-digit or partial values no longer raise server errors.
- An invalid CNP is refused on new contacts too; it is cleared silently only on
  file import.
- The identity fields are visible in the popup of a company's contact person.

## 20.0.1.4.15 (2026-12-22)

- The Personal Data tab is shown again for an individual created from Contacts
  without an employer (#4314): Contacts opens new partners as companies and the
  person/company toggle is gone in 20.0, so the tab is now hidden only for a
  company without parent and with a VAT number. Same rule on the quick-create form.
- Consultant sheet (`readme/FISA_CONSULTANT.md`) and usage page (`readme/USAGE.md`) with
  screenshots in Romanian and English; Romanian translation completed; the demo GIF no
  longer needs an employer to show the Personal Data tab.

## 20.0.1.4.14 (2026-11-24)

- Animated demo for the Apps Store page (`static/description/en/demo.gif`), recorded by `test_capture_gif` and shown under the hero of the page.

## 20.0.1.4.13 (2026-11-03)

- Description rewritten from the code: an invalid CNP is cleared on every new
  contact, the form included, not only at bulk import; documented the silent
  correction of the check digit and the other CNP limitations, the contact name
  without the company and the hidden Contacts tab on company contacts.
- The Personal Data tab follows the Odoo 20 company definition (VAT number);
  the Persons and Companies filters are added by the module.

## 20.0.1.4.12 (2026-10-11)

- Docs: emoji symbols added to the bold headings of the module description, for a uniform look on the Odoo Apps page. No code change.

## 20.0.1.4.11 (2026-10-09)

- Apps Store banner (banner.json).

## 20.0.1.4.10 (2026-10-01)

- Tests for the contact display name with `show_phone`, for contacts with and without a phone (forward-port of the 19.0 CONTACT-001 fix; the 20.0 code already reads only `phone`).

## 20.0.1.4.9 (2026-09-29)

- Own module icon, instead of the generic gears it had.
