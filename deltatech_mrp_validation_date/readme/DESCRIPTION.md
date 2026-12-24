Tracks the exact date when a manufacturing order is validated (marked as done),
giving production managers a reliable audit trail of order completion times.

**✨ Key features:**

- Adds a **Validation Date** field to the manufacturing order form, automatically
  populated when the order is finished with the **Produce** or
  **Produce All** button.
- The date is written only when the order is actually finished: if Odoo asks about
  a backorder or about the consumed quantities and the question is discarded,
  nothing is written.
- The field is read-only on the form — it is set by the system, not typed in by
  the user.
- Works alongside the standard MRP scheduling fields (scheduled date, start date)
  to provide a complete production timeline.
