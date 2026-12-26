## 20.0.0.0.6 (2026-12-25)

- Documentation: screenshots taken on Odoo 20.

## 20.0.0.0.5 (2026-12-03)

- Port of the 19.0 fixes (#4091). Security: the Partner Email field of the sales analysis is restricted to the Sales / Administrator group (sales managers); other users can no longer read, filter or group by customer emails. Tests added, including a negative access test.
- Development status lowered from Production/Stable to Beta; file headers name the real author.
- Consultant sheet with screenshots (RO in `static/description/`, EN in `static/description/en/`); added `readme/USAGE.md`. The captures come from 19.0 and should be refreshed on 20.0.

## 20.0.0.0.2 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 20.0.0.0.1 (2026-10-02)

- Migration to Odoo 20: the partner email is added to the Sales Analysis through the new `_select_dict` / `_groupby_list` hooks.

## 19.0.0.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
