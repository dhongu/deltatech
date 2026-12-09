## 20.0.1.1.18 (2026-12-09)

- On a quotation with an order type, the values set by the type (e.g. salesperson, sales team, warehouse) are
  kept when the customer is chosen after the type. Before, the standard recomputed them from the customer and
  the salesperson, so the order could be invoiced on the journal of the type and delivered from another
  warehouse.
- Port of 19.0.1.1.23 (dhongu/deltatech#4622).

## 20.0.1.1.17 (2026-10-22)

- Listed on Odoo Apps as *Record Types* (was *Record Type*). The technical name `deltatech_record_type` does not change.

## 20.0.1.1.16 (2026-10-09)

- Apps Store banner (banner.json).

## 20.0.1.1.15 (2026-10-04)

- TYPE-001 (security): the default values of a record type (`record.type.default.values`) had no company rule, so a user of company A could read, change or delete the default values of a company-B record type (applied afterwards on that company's sales, purchases and invoices). The default values now follow the company of their record type (values of shared record types stay visible to everybody), and moving a default value to another record type requires write access on the target type.
- Port of 19.0.1.1.18 (dhongu/deltatech#3116). In 20 the company rule is a global row (no group, `crud`) of `security/ir.access.csv` instead of an `ir.rule` in `security/record_type_security.xml`.

## 20.0.1.1.14 (2026-10-01)

- Quotations without an order type accepted/signed or paid by the customer in the portal are confirmed again:
  the order type check applies only to internal users, not to portal/public users or to the confirmation made
  by an online payment.

## 20.0.1.1.13 (2026-09-29)

- Own module icon, instead of the generic gears it had.
