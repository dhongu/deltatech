## 19.0.1.4.0 (2026-12-24)

- **The station's printers are known in Odoo**: Terrabit Connect with the **Labels** feature on sends
  the printers it can use at heartbeat (key `printers`); the station form lists them in the
  **Printers** tab. The list is read-only and follows the station: no key keeps the previous
  list, an empty list clears it. Older agents do not send it.
- The reported data is checked (types, lengths, address, at most 200 printers): unusable entries are
  skipped with a warning in the log, and the heartbeat still succeeds.
- Feature modules read the list from `station.printer_ids` (`deltatech_print_queue` offers it when a
  printer is defined).

## 19.0.1.3.0 (2026-12-02)

- **A repeated error keeps one job**: when a job fails with the same error as an earlier job in
  error (same station, job type, callback and error text), the earlier jobs are deleted and the
  latest one shows **Repeats** and **First error**. A device that can not be reached no longer
  leaves one job in error per run. A different error stays a separate job.
  `deltatech_tc.group_errors = 0` turns grouping off.
- **Jobs in error are kept 7 days** (was 90): a repeated error now lives on in its latest job,
  so the history is short. Set `deltatech_tc.error_ttl_days` to keep them longer.
- The migration groups the jobs already in error the same way.

## 19.0.1.2.7 (2026-11-15)

- The heartbeat answer (`/tc/heartbeat`) carries `lang`, the language of the station company's
  partner (`en_US` when it has none). Terrabit Connect set to **Auto** uses it for its
  interface: Romanian for `ro_*`, English otherwise. Older agents ignore the key.
- Docs: the agent's interface is available in Romanian and English; the consultant sheet covers
  the language in the initial setup, the first heartbeat and the checks, and shows the app screenshots.

## 19.0.1.2.6 (2026-11-15)

- Docs: screenshots of the Terrabit Connect app (main window, job queue, settings) in the
  description and the configuration section. The download address is now written out in
  full, because the Odoo Apps page turns links in the description into plain text. No code
  change.

## 19.0.1.2.5 (2026-11-07)

- The station shows the fiscal driver and the devices Terrabit Connect simulates (from the
  heartbeat): a **Simulation** ribbon and a warning on the form, highlighted rows in the list.
- Consultant sheet (`readme/FISA_CONSULTANT.md`), usage with screenshots, and the test that
  generates them (`tests/test_screenshots.py`).

## 19.0.1.2.4 (2026-10-11)

- Docs: emoji symbols added to the bold headings of the module description, for a uniform look on the Odoo Apps page. No code change.

## 19.0.1.2.3 (2026-10-03)

- TC-001 (security): downloading a station config (`/tc/config/<station_id>`) read the station as superuser, so a Terrabit Connect manager limited to company A could download the config, including the API key, of a station of company B by changing the id in the URL. The station is now looked up with the manager's own rights: a station of a company the manager does not have access to answers 404, like a missing one; the API key itself is still read as superuser.

## 19.0.1.2.2 (2026-09-30)

- New Apps Store banner, with the module icon, and the job retry and queue cleanup feature.

## 19.0.1.2.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.2.0 (2026-09-29)

- **Atomic claim.** `/tc/poll` locks the rows it hands out (`FOR UPDATE SKIP LOCKED`). Two
  simultaneous polls with the same key (a second workstation installed by copying the
  profile) could both receive, and run, the same job.
- **Lost results.** A job claimed longer than `deltatech_tc.claim_timeout_minutes` (15)
  without a result used to stay `claimed` for ever. A retry-safe job (`ping`, an
  `http_request` with `GET`/`HEAD`; extend `_tc_is_retry_safe()` for other read-only types)
  is offered again, up to `deltatech_tc.max_attempts` (3), then fails. Any other job is left
  `claimed`: it may have run, and its late result is still accepted.
- **Retry** button on the job (managers): error or stuck jobs go back to `pending`. No
  `sudo`, so a read-only user cannot re-run a job over RPC either.
- **Daily cleanup** cron: `done` jobs older than 30 days and `error` jobs older than 90 are
  deleted; pending jobs can expire after `deltatech_tc.pending_ttl_hours` (off by default).
- New field `attempt_count`, new **Claimed** filter.

## 19.0.1.1.3 (2026-09-29)

- The endpoints accept only the `X-Station-Key` header. The legacy `X-Agent-Key` fallback
  is removed: every Terrabit Connect release since 1.5 sends `X-Station-Key`.
- Documentation describes the Tauri desktop agent (Windows, macOS, Linux) and where to
  download it, how to import `station.conf`, and that job polling must be enabled on the
  workstation (`TERRABIT_POLL_JOBS=1`). `TERRABIT_HEARTBEAT_SEC` is no longer documented:
  the heartbeat interval is fixed at 300 seconds.
- New `readme/ROADMAP.md`.

## 19.0.1.1.2 (2026-09-25)

- Security: `/tc/poll` returns only the jobs queued for the calling station. It used to
  claim every pending job of the station's company and reassign it, so one station could
  take (and read the payload of) jobs meant for another workstation.
- Security: `/tc/result` accepts a result only for a job in state `claimed` (409 otherwise).
  A finished job could be re-posted, overwriting its result and replaying the callback.
- `/tc/poll` caps `limit` to 1–50; `/tc/result` rejects a non-integer `job_id` with 400.

## 19.0.1.1.1 (2026-08-15)

- Fix: added the missing `bus` dependency. The manual heartbeat notification
  uses `self.env["bus.bus"]._sendone()`, which is defined in `bus`. The module
  only worked when another addon in the same database brought `bus` in.

## 19.0.1.1.0 (2026-08-11)

- **New job type `http_request`** — the station performs an HTTP call inside the customer's local
  network on Odoo's behalf, so cloud-hosted Odoo can reach devices that answer only on the LAN
  (sorting lines, scales, PLCs, label servers) without a VPN, a fixed IP or an inbound port.
- `_tc_enqueue_http()` helper, `response_dict()` / `response_json()` readers, payload validation
  (scheme, host, HTTP method).
- Callbacks: `_process_result` now invokes `(record, method)` registered on the job. Only methods
  prefixed `_tc_` may be called, checked both when queuing and at call time.
- The allow-list of reachable hosts is configured on the workstation
  (`TERRABIT_HTTP_ALLOW`), never from Odoo.

## 19.0.1.0.0

- Station registry, outbound job queue, REST endpoints (`/tc/heartbeat`, `/tc/poll`, `/tc/result`,
  `/tc/config/<id>`) and the `ping` job type.
