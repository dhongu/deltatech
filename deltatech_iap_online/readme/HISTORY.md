## 20.0.1.3.1 (2026-12-25)

- Users who are not administrators can no longer set the status, the control fields (request token, callback
  URL, database, company, credits) or an activation when they create a request.
- Only a request prepared by the module is sent again after 10 minutes. A request still waiting at the moment of
  the upgrade is not sent again: start it once more.
- A usage entry (*Done*) is created by server code with superuser rights or by an administrator.
- Port of 19.0.1.3.2.

## 20.0.1.3.0 (2026-12-03)

Port of 19.0.1.3.0 (deltatech#4495):

- The services of a shared wallet show the same balance: when the answer of the Terrabit server lists the services
  of the wallet (`wallet_services`), its balance is written on every activated service of that list on the same
  server, not only on the service that asked. A SAGA export or a Refresh Credits on any service updates them all.
  With an older server nothing changes.

## 20.0.1.2.2 (2026-11-19)

- Button icons use Odoo 20 Material Symbols names instead of Font Awesome classes, which Odoo 20 no longer styles: the buttons showed fragments of the icon name instead of the icon.

## 20.0.1.2.1 (2026-11-16)

- Empty `__init__.py` restored: the OCA tools (manifestoo, oca-checks-odoo-module) do not
  recognize a module without it, so the CI of the suites that depend on this module failed.
  The module still has no Python code and still imports on Odoo Online.
- Explicit Odoo Online marker: `"online": true` in `static/description/banner.json`
  (the banner no longer infers it from the missing `.py` files).

# 20.0.1.2.0

- A request created with a status (*Done*) is not sent to the server: a service module records with it
  a charge the server reported otherwise (e.g. the ANAF authorization of `l10n_ro_anaf_token_online`),
  so it shows in **Credit Usage** (forward port of 19.0.1.2.0).

# 20.0.1.1.0

- **Credit Usage**: each request keeps the credits it used and the credits left after it, as the
  Terrabit server answers them; a list, a graph and a pivot by service and month, with a total.
- **Settings > Terrabit Credits**: the services with their credits left and the credit usage, for
  the administrator, without the developer mode.
- **Credit Usage** button on the service form.
- **Credits Left** shows 3 decimals (forward port of 19.0.1.0.1): an answer may cost 0.001
  credits (one AWB), which showed as 0.00.

# 20.0.1.0.1

- Apps Store banner: the "IAP" label shows that the module works with IAP credits.

# 20.0.1.0.0

- Migration to 20.0: access rights in `security/ir.access.csv`, `get_str` for the database
  UUID, `index` of a manual field is a selection (`btree`).

# 19.0.1.0.0

- First version: services and requests, activation by callback, credits (refresh, buy), retry of a
  request without answer.
- Consultant sheet (`readme/FISA_CONSULTANT.md`), `readme/USAGE.md` and screenshots (RO, EN).
