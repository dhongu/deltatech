## 19.0.1.1.5 (2026-12-02)

- The date and time of the journal follow the user's timezone, not the server clock (UTC in production): the time in the log matches the chatter again, and the activity done after midnight is no longer recorded on the previous day.
- Only the messages and notes written by a user tick **Chatter Message**. The automatic notes posted by Odoo (for example when the initial demand of a line changes) stay in the log as `System note:` lines and no longer inflate the message count of the report. The text of a message is logged on one line, without the blank lines left by its HTML.
- The previous lines of a transfer are logged by their names, instead of the technical `stock.move(7, 8)`, and a journal entry is named after its transfer, user and date (for example `WH/OUT/00003 – Ana Popescu – 12/02/2026`) instead of `stock.picking.activity.record,5`.
- Romanian translation: the transfer is called *Transfer*, as in standard Odoo, instead of *Ridicare*.
- Consultant sheet (in Romanian), usage guide with screenshots and demo animation; the description names the menu as it is, **Inventory > Reporting > Activity Records**.

## 19.0.1.1.4 (2026-10-17)

- The validation journal records each transfer with its own quantity: when several transfers were validated together, every journal received the quantity of the last one of the batch (and, in mixed batches, the entries/exits/internal moves of the others).
- A validation is recorded only when the transfer is actually done. A validation stopped at the backorder wizard, then closed or abandoned, no longer counts as validated and no longer reports handled quantities; it is recorded when the wizard completes the transfer.

## 19.0.1.1.3 (2026-10-03)

- PICKACT-001 (security): the picking activity journal (`stock.picking.activity.record`) had no company rule and every stock user had full create/write/delete rights on it, so the journal of other companies could be read, and entries could be edited, deleted or forged (including the user they are attributed to). The journal now stores the company of its picking (`company_id`) with a multi-company record rule, and stock users only read it: the entries are written by the logging itself (as superuser), and only system administrators can still change or delete them by hand. The automatic cleanup (Data Recycle) is unaffected.

## 19.0.1.1.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.1.1 (2026-08-24)

**Fix** — logging no longer fails when an operation that is not saved yet is
deleted from the transfer form.

The web client refers to unsaved lines through virtual ids (`virtual_7149`).
The description of the commands on the x2many fields read this id as if it were one
from the database, and the operation ended with `Expected singleton` — the log of the
whole write was lost, including the legitimate changes made at the same
time. The defect was reported on the equivalent module for sale orders,
which had exactly the same code.

Now the ids that are not numeric are displayed as text, and a line deleted
in the meantime is reported by id, without being read from the database anymore.

## 19.0.1.1.0 (2026-08-15)

**Fix** — the activity log no longer stores the content of binary fields.

Changing a binary field on the transfer (the AWB label, the signature) wrote into
`activity_log` the whole base64 content of the file. On a production
instance this meant an average of 32 kB per record, with peaks of 1.7 MB,
and about 1.7 GB in the database with only two months of activity kept.

Now:

- binary fields are ignored completely when logging — they are no longer even
  read from the filestore, so writing on the transfer is even faster;
- the logged field values are truncated to 200 characters (2000 for
  x2many fields, described line by line), with the number of
  truncated characters marked;
- the chatter messages are truncated to 2000 characters;
- the log of one day is capped at 64 kB, keeping the recent activity.
