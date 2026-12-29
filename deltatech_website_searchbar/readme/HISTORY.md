## 19.0.1.0.5 (2026-12-29)

- Fix: when the search term was deleted or shortened below 4 characters while the results for the
  longer term were still loading, the results menu opened again for the old term
  (dhongu/deltatech#3706).
- Added the consultant sheet and the usage guide with screenshots; the description matches what the
  module does.

## 19.0.1.0.4 (2026-11-14)

- Apps Store banner: the "Odoo Online" badge shows that the module has no Python code and installs on
  Odoo Online.

## 19.0.1.0.3 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.0.2 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.0 (2026-08-14)

- Migration to 19.0: the website search bar is no longer a `publicWidget` (`@website/snippets/s_searchbar/000`), it is the `SearchBar` public interaction (`@website/snippets/s_searchbar/search_bar`). The override was rewritten as a `patch()` on that interaction -- the debounce delay is now set on the `t-on-input` entry of `dynamicContent` in `setup()`, and the minimum term length is checked in `onInput()` against `this.inputEl.value` instead of the removed `this.$input`. Behaviour is unchanged: 800 ms debounce and no request under 4 characters.
