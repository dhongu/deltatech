## 20.0.1.0.2 (2026-12-23)

- Added the Odoo Apps page (`index.html`), generated from the readme files.

## 20.0.1.0.1 (2026-12-23)

- Published on the Odoo Apps Store at 40 EUR.

## 20.0.1.0.0 (2026-12-21)

- Migration to Odoo 20: the view on Owl 3 (`useProps`, signal refs, `proxy` state, `this.` in
  the templates, `t-out`), Material Symbols icons instead of Font Awesome (view switcher
  `shuffle`), the control panel slots renamed to `control-panel-*`, and `mail_tracking` added
  to the dependencies (`mail.tracking.value`, read for the stage history, lives there in 20).
- Screenshots (RO and EN), demo GIF and Apps banner regenerated on 20; the screenshot test keeps
  the action title on its filtered copies (`copy()` adds " (copy)" to the name in 20).

## 19.0.1.0.0

- First version: `pipeline_flow` view type and the CRM > Reporting > Pipeline Flow menu, a
  Sankey diagram of the opportunities' stage paths with won/lost outcomes, backward moves,
  count/value switch and drill-down.
