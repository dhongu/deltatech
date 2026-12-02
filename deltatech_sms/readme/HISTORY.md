## 19.0.1.0.4 (2026-12-02)

- The provider refusal reason now reaches the failed SMS notification (`failure_reason`, decoded to text).
- Standard IAP calls (account create/verify/update_sender) no longer fail with `KeyError: messages`; a non-JSON Wapi error no longer raises.

## 19.0.1.0.3 (2026-11-03)

- Description rewritten from the code: the custom endpoint with {number}/{content} is gone; only the 4Pay and Wapi providers are supported.
- Configuration path and limitations (no delivery reports, fixed endpoints) documented.

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
