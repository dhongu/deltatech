## 20.0.1.3.2 (2026-12-14)

- Category *Extra Tools* instead of *Hidden/Tools*, so the module is listed on the Odoo Apps Store.

## 20.0.1.3.1 (2026-11-16)

- Empty `__init__.py` restored: the OCA tools (manifestoo, oca-checks-odoo-module) do not
  recognize a module without it, so the CI of the suites that depend on this module failed.
  The module still has no Python code and still imports on Odoo Online.
- Explicit Odoo Online marker: `"online": true` in `static/description/banner.json`
  (the banner no longer infers it from the missing `.py` files).

## 20.0.1.3.0 (2026-11-16)

- Ported to Odoo 20, still a data-only module that can be loaded on Odoo Online from
  **Apps > Import Module**. The side panel moves to Owl 3: the props are declared with
  `useProps`, the state is a `proxy`, the root element is a `signal.ref()` and the window
  resize is followed with `useListener`. `SIZES` comes from `@web/core/ui/ui_utils` (the
  `@web/core/ui/ui_service` module is gone) and the screen size is read from the `UIPlugin`.
- The buttons of the panel use the Material Symbols icons of Odoo 20 (`oi` with `data-icon`):
  Font Awesome is no longer loaded and the buttons showed no icon.

## 19.0.1.3.0 (2026-11-16)

- Data-only module, available on Odoo Online: the empty `__init__.py` and the Python test runners
  (`tests/test_js.py`, `tests/test_screenshots.py`) were removed. Odoo Apps treats any `.py` file
  as Python code and showed the module as not available on Odoo Online. The module can now be
  loaded on Odoo Online from **Apps > Import Module**. The JavaScript tests
  (`static/tests/side_panel.test.js`) stay in the module and run with the web unit tests
  (`/web/tests?filter=deltatech_web_side_panel`).
- The asset paths in the manifest are listed file by file instead of with glob wildcards: the
  import of a module zip refuses `*` and `**` in the asset paths.

## 19.0.1.2.0 (2026-11-13)

- A double click on a card or on a row opens the full form of that record. A single click still
  selects it and shows it in the panel. Buttons, links and fields inside a card or a row keep their
  own behaviour, and on a small screen, where the panel is off, a click opens the form as before.

## 19.0.1.1.1 (2026-11-13)

- The form of the panel follows the width of the panel on a wide window. On a window of 1500px or
  more the form sheet kept the width of the window (up to 1500px) and overflowed the panel: the
  right-hand fields were cut off and resizing the panel changed nothing in the form. The sheet and
  the levels above it may now shrink to the panel.

## 19.0.1.1.0 (2026-11-13)

- The side panel can be resized: drag the handle on its left edge (or use the arrow keys on it,
  Home and End for the limits). The width stays between 300 px and 70% of the content area, a
  double click on the handle restores the default width, and the chosen width is remembered in the
  browser for every view that uses the panel. On a wide window (extra-large and up) the form sheet
  now follows the width of the panel instead of keeping the width of its content.

## 19.0.1.0.0 (2026-11-13)

- First release: a side panel with the form of the selected record, for kanban (`side_panel_kanban`)
  and list (`side_panel_list`) views. A click selects the record, the panel moves between records,
  opens the full form, refreshes and closes. The form comes from the action context key
  `side_panel_view_ref`.
