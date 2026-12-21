## 20.0.1.0.8 (2026-12-21)

- `responsible_determination`: the user group recorded on the transfer is now the
  group of the chosen responsible. Before, with products from categories of
  different groups, the first group was recorded even when the balancing chose a
  user from another group.
- Test added for a transfer with products from two category groups.

## 20.0.1.0.7 (2026-11-03)

- Description, summary and banner rewritten after the code: the responsible is
  assigned from the **Responsible** button on the transfer list (or from custom
  code), not automatically; documented the balancing among the members of the
  group.

## 20.0.1.0.6 (2026-10-15)

- `responsible_determination`: the candidates are now only active internal users (not portal) with the Inventory user group who can work in the company of the transfer; before, any member of the category group was a candidate. The number of "Ready" transfers used for balancing counts only the transfers of the same company. If no candidate is eligible the transfer is left unassigned. The "Responsible" button on the transfer list is restricted to Inventory managers.
- `responsible_determination` takes the categories from the moves (not cancelled) instead of the move lines: in a partially reserved transfer the unreserved moves were ignored when choosing the user group.
- Tests added for each case; the list-view arch check accepts bytes as well as text.

## 19.0.1.0.5 (2026-09-29)

- Own module icon, instead of the generic gears it had.
