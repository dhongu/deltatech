## 19.0.1.0.1 (2026-12-12)

- Depends on `web_tour` and `bus` (both auto-installed with `web` anyway), so the tour test runs in
  CI, which installs without auto-install modules.

## 19.0.1.0.0 (2026-12-12)

- First version (backport from 20.0): `step_wizard` form view (numbered steps, Back/Next with client-side and
  optional Python checks, summary step, compact progress on mobile), applied to
  *Export Translation* as an example.
