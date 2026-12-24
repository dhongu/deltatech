# Brief: deltatech_recent_records

## Request

"Istoric recent": a button in the top bar with the last records I opened, on any model, with pins
and Ctrl+K search. It solves a small daily annoyance: "where was I? which order did I have open
five minutes ago?".

## Purpose

Going back to a document you just had open means finding its app, menu and list again. The module
remembers the records each user opens and brings them back in one click.

## Users

Every internal user. No configuration, no access group. Nobody sees another user's history.

## Scope

- **Model:** `deltatech.recent.record` (user, model, record id, last visit, pin date), one row
  per user and record. **Depends on:** `web`, plus `web_tour` and `bus` for the tour test (both
  auto-installed with `web`).
- Any stored model opened in a full-page form view.

## Flow

1. The user opens records as usual; each one kept open for a moment enters the history.
2. The clock-with-arrow button in the top bar opens the list: pinned records first, then the last
   20 grouped by *Today*, *Yesterday* and *Earlier*, each with its picture or app icon, name,
   document type and time ("5 minutes ago").
3. A click reopens the record; a middle click or Ctrl+click opens it in a new tab.
4. The pin on a row keeps the record at the top until it is unpinned.
5. Ctrl+K shows the last 5 records at once and searches by name in the whole history.
6. "Clear history" empties the list; pinned records stay.

## Acceptance criteria

- **CA1:** After opening a record in a form view, it is the first in the list, with its name and
  document type; opening it again moves it to the top without duplicating it.
- **CA2:** Clicking a row opens that record.
- **CA3:** A pinned record appears under *Pinned* and stays there after "Clear history", which
  removes all the others.
- **CA4:** Ctrl+K proposes the last records without typing and finds one from the history by name.
- **CA5:** A user sees only their own history, and only the records they can still read; deleted
  records disappear from the list.
- **CA6:** Records opened in dialogs, new unsaved records and wizards do not enter the history.
- **CA7:** The history keeps at most 50 unpinned records per user.

## Edge cases

- Paging quickly through records: only those kept open for at least 0.7 seconds are remembered.
- The record on screen is marked "Open now" and is left out of the Ctrl+K proposals shown without
  typing, so that Enter goes to the previous one.
- Records of a company that is not active are hidden, not forgotten.
- A renamed record shows its current name: names are read when the list opens, not stored.

## Decisions taken

| Decision | Chosen option | Reason |
|---|---|---|
| Where the history is kept | On the server, per user | It follows the user from the office to the phone, and pins are not lost with the browser cache. |
| What is stored | Model and id only, never the name | Names stay current, and nobody keeps the name of a record they lost access to. |
| Administrator access | None: the rule is the same for everybody | It is a personal shortcut, not a tool to monitor colleagues. |
| Reopening | The record's own form action, without the previous breadcrumbs | Same form as a link from another document; the history itself is the way back. |
| Row picture | The avatar where the model has one, otherwise the icon of the model's app | Documents are told apart at a glance, with nothing to configure. |
| History size | 50 kept, 20 shown in the menu | The menu stays short; Ctrl+K covers the rest. |

## Open decisions

None.

## Out of scope

- Lists, reports and dashboards in the history (records only).
- Sharing the history or the pins with colleagues.
- A shortcut that switches between the last two records (a proposal for a later version).
