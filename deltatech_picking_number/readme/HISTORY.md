## 19.0.1.0.4 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.3 (2026-12-08)

- Backorders, returns and duplicated transfers no longer inherit the request number of the original transfer (`request_number` is not copied). They can be numbered and deleted again. The migration clears the request number inherited by existing copies (transfers whose reference differs from their request number).
- The "Allocate number" button is shown only on transfers that can still be numbered: not yet numbered, not cancelled, and whose operation type has a request sequence.

## 19.0.1.0.2 (2026-12-04)

- Romanian translation of the button, field and error message aligned with the interface.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.1 (2026-10-22)

- Listed on Odoo Apps as *Transfer Numbering on Demand* (was *Picking Number*). The technical name `deltatech_picking_number` does not change.

## 19.0.1.0.0 (2026-10-17)

- Migration to 19.0.
- "Allocate number" works on a set of transfers: each transfer without a request number gets its own number from the operation type's request sequence (on 18.0 the action assumed a single transfer).
- The "document has been numbered" error uses `self.env._` (the translation is unchanged).
