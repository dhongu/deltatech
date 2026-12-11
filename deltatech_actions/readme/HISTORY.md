## 19.0.0.9.14 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.0.9.13 (2026-11-02)

- The *Database Cleanup* section of the general settings is placed before the developer tools,
  no longer at the very end of the page, after *About*.

## 19.0.0.9.12 (2026-10-30)

- The PDF and label cleanups delete in chunks of 200 attachments. Inside a cron,
  each chunk is committed and reported on the cron's progress, and the cleanup
  stops when no time is left for another chunk. Before this, a batch of
  thousands of attachments was deleted in one transaction. On a staging
  database the worker was killed when odoo.sh put the idle build to sleep (the
  log calls this a memory limit), the whole batch was rolled back, and the next
  run started over.
- Indexed `account_edi_document.attachment_id`. Every deleted attachment
  checks this foreign key; without the index each check scanned the whole
  table, and a 1000-row `DELETE FROM ir_attachment` ran past odoo.sh's 66 s
  statement limit.

## 19.0.0.9.11 (2026-10-22)

- Listed on Odoo Apps as *Database Cleanup Actions* (was *Cleanup Actions*), with the same title on the Apps banner.
  The technical name `deltatech_actions` does not change.

## 19.0.0.9.10 (2026-10-17)

- Fixed ACTIONS-002: the old messages cleanup failed when no excluded models were
  set (empty *Excluded models* setting, or a direct call without exclusions).
- Fixed ACTIONS-005: when a deletion was refused (for example by another module's
  protection), the cleanups logged the error and still reported the records as
  deleted, and *Run now* showed *Cleanup done*. The error is now raised: *Run now*
  shows *Cleanup failed* and deletes nothing, and the scheduled action and the
  auto-vacuum job report the failure instead of progress. The XML cleanup skips
  the invoices it cannot clean, counts only what it deleted and reports the rest.
- The duplicate contact and company merges now take the members of a group in
  creation order, so the pair merged first is always the two oldest records.

## 19.0.0.9.9 (2026-10-16)

- Company-name normalization can be started only by administrators and the scheduled action;
  the normalized names (and the contacts' full names) are refreshed immediately.

## 19.0.0.9.8 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.0.9.7 (2026-10-11)

- Docs: emoji symbols added to the bold headings of the module description, for a uniform look on the Odoo Apps page. No code change.

## 19.0.0.9.6 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.0.9.5 (2026-10-08)

- Fixed ACTIONS-001: the duplicate contact merge detached every contact of a
  duplicate group from its company, although only the first two were merged.
  Only the merged pair is detached now; the other contacts keep their company
  until a later run merges them.
- Fixed ACTIONS-003: the XML attachment cleanup grouped attachments by name
  across all invoices, then selected every attachment with that name, on any
  invoice or document, protecting the EDI files of a single invoice. Duplicates
  are now counted per invoice (same invoice, same name, XML); the most recent
  copy is kept, and the EDI documents and the attachments the invoice points to
  (e.g. its UBL XML or main attachment) are never deleted. The *Duplicates*
  setting now applies per invoice.

## 19.0.0.9.4 (2026-10-02)

- Security: the public cleanup methods (`cron_clean_generated_pdfs` on invoices, sale
  orders and pickings, `cron_clean_xml_attachments`, `cron_clean_old_messages` and their
  `*_from_settings` entry points) could be called over RPC by any internal user and then
  selected records across companies with SQL and deleted them with `sudo()`. They now
  require Settings administrator rights (or the cron/superuser) before any selection,
  as does the "Run now" button. **Behavior change:** a cron configured to run these
  cleanups as a non-administrator user now fails with an access error.

## 19.0.0.9.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.0.9.2 (2026-09-23)

- Overrides that call `super()` without returning its result now pass it on
  (pylint-odoo `missing-return`). The parent methods return `None` today, so the
  behavior is unchanged.

## 19.0.0.9.1 (2026-09-23)

- The attachment cleanup queries for invoice XMLs and picking PDFs are built with
  `SQL()` instead of f-strings with optional clauses; the executed SQL is unchanged.

## 19.0.0.9.0

- A single attachment with a NULL `file_size` raised
  `TypeError: unsupported operand type(s) for +=: 'int' and 'NoneType'` and killed the
  whole cleanup run. All three PDF cleanups summed `file_size` with a bare `+=`, and
  the column is nullable. Inside the auto-vacuum job the failure is invisible:
  `_run_vacuum_cleaner` logs the exception, rolls the transaction back and moves on, so
  a crashing cleanup is indistinguishable from one that had nothing to delete. Found on
  a staging database where it had silently stopped the sale order cleanup dead -- the
  cron reported success, `done` stayed 0, and not one attachment was removed.

## 19.0.0.8.0

- Fixes a risk introduced in 19.0.0.7.0: the auto-vacuum hooks could get Odoo's
  own auto-vacuum job deactivated. `_run_vacuum_cleaner` reports progress as
  `_commit_progress()` with no arguments, so the cron's `done` counter stays at
  zero however much the vacuum methods deleted; `ir.cron._process_job` then
  treats a job as failed when it timed out `CONSECUTIVE_TIMEOUT_FOR_FAILURE`
  times *and* `done` is zero, and `_update_failure_count` deactivates a cron
  that failed 5 times over 7 days. A cleanup with a large backlog is exactly
  what pushes the job over its time limit run after run -- and switching off
  `base.autovacuum_job` would take `_gc_file_store` and every other core vacuum
  with it. The hooks now report the real batch size, which keeps `done`
  non-zero and makes that verdict impossible.
- The hooks also stop asking to be requeued when the run has less time left than
  one and a half times the batch just done, so a batch is never cut off partway.
  Observed on a staging build: three consecutive auto-vacuum runs at 15:13,
  15:17 and 15:33 with `timed_out_counter` climbing 1, 2 -- one short of the
  failure threshold.

## 19.0.0.7.0

- The invoice, sale order and AWB label cleanups can now also run from Odoo's daily
  auto-vacuum job, controlled by a new switch in Settings > General Settings >
  Database Cleanup ("Run cleanups from the auto-vacuum job"), off by default.
  This exists for restored copies: `base/data/neutralize.sql` switches *every*
  cron off except `base.autovacuum_job`, so a neutralized staging database cannot
  tidy itself up through the crons. Another module's `neutralize.sql` cannot switch
  a cron back on either -- `neutralize_database()` iterates the installed modules in
  the arbitrary order Postgres returns them, so `base`'s blanket disable may run
  last and undo it. Hanging the cleanup off the auto-vacuum job is the only
  order-independent way.
- Each hook returns `(done, remaining)`, the shape `_run_vacuum_cleaner` uses to
  requeue a method within the same run, so a large backlog is cleared in one pass
  instead of one batch per day -- inside the cron's own time budget. A dry run never
  reports work remaining: it selects the same rows every call, and would otherwise
  spin until the cron ran out of time, starving the other vacuum methods.

## 19.0.0.6.0

- Cron code no longer carries call arguments. The cleanup crons ship in a
  `noupdate="1"` data file, so the `code` field of an already-created cron is
  frozen the day the database is created -- every later change to those
  arguments was silently ignored. Measured on a production instance: the module
  reported 19.0.0.5.0 while its AWB label cron was still running
  `cron_clean_generated_pdfs(limit=50, pattern="Label%", max_date_days=90)`, a
  limit five times smaller than the daily inflow and a pattern matching less
  than 60% of the real label names, with not a single `deltatech_actions.*`
  system parameter in the database. Nothing failed and nothing was logged: the
  crons ran green every night and deleted almost nothing.
- Added a migration that rewrites the `code` of existing crons to the
  parameterless `*_from_settings()` entry points. To keep the switch from
  changing what a cron deletes, the arguments found in the old code are copied
  into the matching system parameters first: an argument written explicitly in
  the old call wins, one the old call never passed keeps the module default.
  Parameters already set from the Settings screen are never overwritten, and a
  cron edited by hand is left untouched with a warning in the log.
- Added tests asserting that no cron in the data file passes arguments and that
  every method it names exists, so the problem cannot come back unnoticed.
