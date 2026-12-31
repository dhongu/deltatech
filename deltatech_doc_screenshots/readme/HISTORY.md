## 19.0.1.6.0 (2026-12-31)

- New `product_photos` helper: `product_photo("lamp")` returns a real product photo, ready for
  `image_1920`, instead of a shape drawn by each test. The photos are the ones shipped with Odoo
  Community, read from disk; `product_image` returns the PIL image, for tests that need to add a
  watermark or another defect.
- 12 photos that Odoo does not have (engine oil, additives, oil filter, brake parts, car battery, mugs),
  AI-generated without brands or text, in `static/product_photos/`.

## 19.0.1.5.3 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.5.2 (2026-12-06)

- `highlight`: the outline and the numbered badge are now drawn in a layer attached to `body`
  (maximum `z-index`), positioned from `getBoundingClientRect` and followed on every frame,
  instead of inside the highlighted element. They are no longer clipped by containers with
  `overflow` (status bar, lists, scrollable content), covered by neighbouring rows or lost on an
  OWL re-render, and they also work on `<input>` elements. The badge stays in the top-left corner.

## 19.0.1.5.1 (2026-11-24)

- The demo GIF is kept only in English (`static/description/en/demo.gif`), the language of the Apps Store page; the Romanian copy is removed.

## 19.0.1.5.0 (2026-11-22)

- `capture_gif`: smaller demo GIFs by default. `scale` defaults to 0.8 (the default 1120×700
  viewport gives a 896×560 GIF) and the new `colors` parameter (default 128) sets the size of the
  global palette, now passed to `GifRecorder.save`. On the `deltatech_chatter` GIF (85 frames) this
  goes from 1.2 MB to about 880 KB with readable text; existing tests need no change.
- Consultant sheet: GIF size and palette in step 3 and in the checks; the demo GIFs are regenerated
  at 896×560.

## 19.0.1.4.1 (2026-11-18)

- `capture_gif`: the opening slide follows the Apps banner (`tb_module_banner`). The edition comes
  from `banner.json` `edition` or, when missing, from the dependencies (Enterprise when the module
  or one of its dependencies has the `OEEL-1` licence), no longer always "Community"; the version
  comes from the manifest instead of a hard-coded "Odoo 19".

## 19.0.1.4.0 (2026-11-14)

- `capture_gif`: the captions are film-style subtitles (white text centred at the bottom on a
  translucent black band that follows the lines), without step numbers; the `num` key is gone.
- A target that would end up under the subtitle is scrolled to the middle of the screen, and the
  Odoo content gets room at its end, so the last fields of a form can rise above the subtitle.
- The GIF is always written to `static/description/` (`en/` for English), also for modules that
  still keep their PNG screenshots in `readme/screenshots/`.
- `demo.gif` is no longer referenced from `readme/USAGE.md`: `tb-gen-index` 1.14.0 shows it first
  in the Overview tab of the Apps Store page.
- Consultant sheet: the demo GIF step (`capture_gif`), where the GIF is written and the checks.

## 19.0.1.3.0 (2026-11-14)

- New `capture_gif(steps, name)`: records a flow as an animated GIF for the Apps Store, with a
  simulated cursor (glide and click ring), letter-by-letter typing and numbered captions, opening
  and closing on a slide built from `banner.json` and the module icon. Global 256-colour palette
  (octree, so links and buttons keep their colour) and merged identical frames keep the file small.
- `capture_screenshots` and `capture_gif` share the browser start-up (`_browser_session`).

## 19.0.1.2.0 (2026-11-03)

- `xlsx_to_html` / `xlsx_shot`: numbers are right-aligned and shown with the cell number format
  (e.g. `#,##0.00` → two decimals, thousands separator); the new `lang` argument picks the
  separators (`ro_RO`: `1.234,56`).

## 19.0.1.1.0 (2026-10-30)

- Screenshots in a second language: `capture_screenshots(shots, lang="en_US")` sets the user's
  language and the browser locale, renders `report_shot` reports in that language and writes the
  files to `static/description/en/` with the same names, for `readme/USAGE.md` on the Apps Store.
  Romanian (`ro_RO`, the default) still goes to the usual folder, for the consultant sheet.
- Any shot value can depend on the language, as `{"ro_RO": ..., "en_US": ...}` (e.g. a
  `:has-text(...)` selector); `click_tab` finds the tab by its English or Romanian label.
- `report_shot` follows the capture language by default (`lang="auto"`); an explicit code still
  pins it.

## 19.0.1.0.2 (2026-10-25)

- The screenshots for the Apps Store (`static/description/`) work again with Pillow 9.0.1, the
  version Odoo 19 pins on Python 3.10: they failed with "module 'PIL.Image' has no attribute
  'Quantize'", a name that exists only since Pillow 9.1.

## 19.0.1.0.1 (2026-10-25)

- `capture_screenshots` lifts Odoo's virtual memory limit (`limit_memory_hard`, RLIMIT_AS) while
  Playwright runs: Chrome inherited it and died at launch on Linux ("Target page, context or
  browser has been closed", SIGTRAP), as in CI. Odoo's own test browser already does this.

## 19.0.1.0.0 (2026-10-25)

- Moved here from `l10n_ro_doc_screenshots` (Romania localization suite, 19.0.1.1.9), in a public
  repository, so every suite and its CI can fetch it without access to a private one. The code is
  the same; `l10n_ro_doc_screenshots` now re-exports `ScreenshotCase` from this module.
