## 19.0.0.1.6 (2026-12-02)

- The Direct Download flag now reaches the PDF handler: it is kept by the action cleaning
  (Print menu) and added to the dictionary returned by `report_action` (buttons), so a report
  with Direct Download checked is downloaded instead of opened in a new tab (#3513).

## 19.0.0.1.5 (2026-10-06)

- Apps Store description: what the module does and why, with a Configuration section for
  the per-report direct download. Summary in English, the same as the banner; support address.

## 19.0.0.1.4 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.0.1.3 (2026-09-23)

- Ported from 18.0 (3dc33e10f): on mobile the PDF handler steps aside and the standard download runs, and a window blocked by the popup blocker no longer throws on `pdfWindow.document.title`, which stopped the download.
