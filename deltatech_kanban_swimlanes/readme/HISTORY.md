## 20.0.1.0.0 (2026-12-22)

- Migration to Odoo 20: the components on Owl 3 (`useProps`, `this.` in the templates, `t-out`),
  Material Symbols icons instead of Font Awesome, the search model patch adapted to the 20
  signals (the query proxy is filtered in place, the default group-by is reset through its
  setter), `model.isReady()` and `env.services.ui.isSmall` (`env.isSmall` was removed).

## 19.0.1.0.0

- First version: swimlanes on every grouped kanban view, with the Swimlanes picker in the search
  bar, lane headers with avatar, count and total, folding, drag and drop and quick create inside
  the lanes.
