## 20.0.1.0.4 (2026-12-26)

- Forward-port of 19.0: the **Users** list moved from a tab of the warehouse notebook to a field under
  **Short Name**. The standard notebook is hidden on databases with one warehouse and one-step
  routes, so the list could not be filled there; the field is now shown to inventory
  administrators on any database, without developer mode.
- Fix: grammar of the English access error message.

## 19.0.1.0.3 (2026-12-04)

- Description: only the Validate button is restricted; the Users tab needs developer mode.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

# 19.0.1.0.2

- Own module icon, instead of the generic gears it had.

# Changelog

## 19.0.1.0.1 (2026-09-23)

- Fix: the tests validated an outgoing picking that is deliberately not
  linked to a sale order, which `deltatech_picking_restrict_entry_exit`
  forbids. `test_user_with_access_can_validate` and
  `test_warehouse_without_users_is_not_restricted` therefore failed
  whenever both modules were installed in the same database, such as on a
  full-suite CI run. The test users are now added to that module's bypass
  group when it is present, so the tests stay about warehouse access only.
