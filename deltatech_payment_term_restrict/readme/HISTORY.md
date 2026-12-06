## 19.0.1.0.0 (2026-12-06)

- Migration to 19.0: the *Can modify payment terms* group no longer uses
  `category_id` (removed from `res.groups`); the editable copies of the payment
  term and due date on the invoice follow the 19.0 form (placeholder, read-only
  when posted, due date hidden when a payment term is set).
- Module icon: the payment term calendar with a lock.
- Romanian translation; the editable payment term on the partner keeps the *Payment Terms* label.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store; Apps Store banner
  refreshed for 19.0.
- Tests: a user in the group can change the payment term on the partner.
