Decide who may validate the transfers of each warehouse: a warehouse can carry a list of
authorized users, and only those users can click **Validate** on its transfers. Other stock users
keep working with the transfers (they can see, prepare and edit them), but the transfers are
validated only by the people responsible for that warehouse.

- **Users per warehouse**: a **Users** field on the warehouse form lists the users allowed to
  validate its transfers. It is shown to inventory administrators, on any database, including
  one with a single warehouse and one-step routes.
- **Validation check**: when a user who is not in the list clicks **Validate** on a transfer whose
  operation type belongs to that warehouse, the validation is refused with an access error that
  names the user and the warehouse.
- **Only validation is restricted**: viewing, creating, editing, confirming and cancelling
  transfers follow the standard Odoo access rights.
- **Validate button only**: stock moves done without the **Validate** button of a transfer
  (Point of Sale sessions, manufacturing orders, scrap, inventory adjustments) are not checked.
- **Opt-in per warehouse**: a warehouse with an empty **Users** list is not restricted; everyone
  with inventory rights can validate its transfers.
