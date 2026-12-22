# Brief: deltatech_business_process_github

## Request

2026-12-22, Dorin Hongu (translated from Romanian): "I did something in
terrabit_helpdesk_connector, and I want us to do something similar in
deltatech_business_process." Follow-up answers in the same conversation: the data should be
stored in GitHub; through the connection the customer sees the processes and steps, runs UAT
tests, and opens and follows issues.
Context: the customer database runs on Odoo.sh, where a second database or a PostgreSQL FDW is
not available.

## Scope

During an implementation, Terrabit documents the business processes in its own database and
the customer tests them in theirs. Today the two sides exchange processes by JSON export/import
and report test results and issues by e-mail or by hand. With this module, a private GitHub
repository becomes the shared store of one implementation project. Each Odoo database keeps a
local, synchronized copy, so lists, filters and reports work as usual. The customer sees the
processes and steps, records UAT results and opens issues that Terrabit receives as GitHub
issues.

## Who operates

- **Terrabit consultant** (Terrabit database, group *Business Admin*): links the project to the
  repository, publishes the processes, answers and solves the issues (in Odoo or directly in
  GitHub).
- **Customer key user / tester** (customer database, groups *End User* and *Process
  Responsible*): reads processes and steps, runs UAT tests, opens and follows issues.
- **Customer administrator** (*Business Admin*): sets the repository and the token on the
  project.

## Framing

- Suite and technical name: `deltatech` / `deltatech_business_process_github`.
- New module, extension of `deltatech_business_process`. Not merged into the base module so
  that its current users do not get a GitHub dependency, a cron and outgoing HTTP calls.
- `depends`:
  - `deltatech_business_process`: the models being synchronized, the `process.json` format
    of the process library and its export wizard (used to write `process.json`).
  - no other module; GitHub REST calls use `requests`, already an Odoo dependency.
- New models:
  - `business.github.outbox`: queue of pending writes to GitHub (record, operation, payload,
    stable `request_key`, attempts, last error), retried by cron.
- Standard models extended (fields added):
  - `business.project`: `github_repo` (owner/name), `github_role` (*Publisher* / *Subscriber*), `github_token`
    (`groups="deltatech_business_process.group_business_process_manager"`), `github_last_sync`, `github_sync_state`,
    `github_sync_error`, `github_etags` (JSON, for conditional requests).
  - `business.process`: `github_path` (path of `process.json` in the repository),
    `github_sha` (blob sha of the last import or publish).
  - `business.process.step`: `github_key` (step code in the source `process.json`) and
    `active` (a step removed from the repository is archived).
  - `business.process.test`: `github_path` (`tests/<key>.json`), `github_sha`.
  - `business.issue`: `github_number` (issue number, partial unique index per project),
    `github_url`, `request_key`.
  - `mail.message`: `github_comment_id`, so a comment is never imported or sent twice.
  - `ir.attachment`: `github_path`, for files stored under `attachments/`.

### Repository layout

```
processes/<process code>/process.json      written by Terrabit (existing library format)
tests/<project code>-<test key>.json       one file per business.process.test, written by the customer
attachments/<issue number>/<file name>     files attached to issues
GitHub Issues                              one issue per business.issue
```

Issue labels: `bp:state:<state>`, `bp:severity:<severity>`, `bp:category:<category>`,
`bp:process:<process code>`, `bp:step:<step code>`. GitHub only knows open/closed: the
detailed `business.issue.state` travels in the `bp:state:` label, and `closed` also closes the
GitHub issue.

## Flow

Customer side:

1. The administrator opens the project, tab **GitHub**, fills in the repository and the token
   and presses **Connect**. The module checks access and shows the repository name.
2. The administrator presses **Sync now** (later the cron does it). The processes and steps of
   the repository appear in the project, read-only.
3. The tester opens a process and creates a **User Acceptance** test. The step tests are
   generated as today.
4. The tester sets each step test to Passed or Failed, fills in observations and closes the
   test. The test file is written in the repository.
5. On a failed step, the tester creates an issue and presses **Send** (existing button). The
   issue is created in GitHub with the labels, and its number and link appear on the issue
   form. A draft issue stays local.
6. The tester and Terrabit discuss in the issue chatter; the messages appear as GitHub comments
   and vice versa.
7. When Terrabit marks the issue *Solved*, the tester sees the new state after the next
   sync, retests and closes it.

Terrabit side (project role *Publisher*):

1. The consultant links the same project to the repository and presses **Publish processes**.
   The processes and steps are written as `processes/<code>/process.json`.
2. On sync, the customer tests and issues appear in the Terrabit project.

## Acceptance criteria

- **CA1:** Project without a repository → the **GitHub** tab shows only the connection
  fields; **Sync now** is hidden.
- **CA2:** Wrong token or repository → after **Connect**, a readable error appears on the
  project ("no access to owner/name") and nothing is synchronized.
- **CA3:** Repository with two processes in `processes/` → after **Sync now**, the project shows
  the two processes with their steps, the same codes and names as in `process.json`.
- **CA4:** A synchronized process or step → its fields are read-only in the customer database;
  a process created locally, without `github_path`, stays editable.
- **CA5:** The process changes in the repository (a step added) → after the next sync, the new
  step appears; a step removed from the repository is archived, not deleted.
- **CA6:** The tester closes a UAT test → the file `tests/<project>-<key>.json` exists in the
  repository with the result, observations and tester name of every step.
- **CA7:** The same test is closed, reopened and closed again → the same file is updated (no
  second file).
- **CA8:** The tester creates an issue from a failed step and presses **Send** → a GitHub issue appears with the
  title, description, the author name in the text and the labels `bp:state:`, `bp:severity:`,
  `bp:process:` and `bp:step:`; the Odoo issue shows the number and a link to it.
- **CA9:** GitHub is unreachable when the issue is created → the issue is saved in Odoo with
  "Pending sync", the outbox keeps it, and the cron creates it in GitHub later, once.
- **CA10:** The GitHub issue gets the label `bp:state:solved` and a comment → after the sync,
  the Odoo issue is *Solved* and the comment appears in the chatter with its author name.
- **CA11:** A message posted in the issue chatter (not an internal note) → it appears as a
  GitHub comment, with the Odoo author name in the text; an internal note is not sent.
- **CA12:** A file attached to an issue message → it is stored under
  `attachments/<issue number>/` and the GitHub comment contains a link to it.
- **CA13:** The customer closes the issue → the GitHub issue is closed with the label
  `bp:state:closed`.
- **CA14:** Nothing changed in the repository since the last sync → the sync sends only
  conditional requests (ETag) and updates no record.
- **CA15:** On a *Publisher* project, **Publish processes** writes one
  `process.json` per process, in the format read by the process library.

## Edge cases

- **Multi-company:** the cron synchronizes each project with the company of that project; the
  outbox runs with the company of the record.
- **Repeated action:** each write to GitHub carries a stable `request_key` (database + record +
  operation); before creating an issue, the module searches for an open issue with that key in
  a hidden marker of the body, so a lost confirmation does not create a duplicate.
- **Conflict on a test file:** the Contents API refuses the write if the file changed (sha); the
  module reloads the file and retries once, then shows the error on the test.
- **Issue edited on both sides between two syncs:** GitHub wins for state and labels, Odoo wins
  for nothing; local changes still in the outbox are sent after the import.
- **Insufficient rights:** only *Business Admin* sees and sets the token; the token is never
  shown back in the form and never written in logs.
- **Missing data:** a `process.json` that does not parse is skipped, with its path in
  `github_sync_error`; the other processes are still imported.
- **Issue deleted or transferred in GitHub:** the Odoo issue keeps its data and is
  not deleted; the sync no longer updates it.
- **Rate limit:** on HTTP 403/429 with `X-RateLimit-Remaining: 0`, the sync stops and resumes
  after `X-RateLimit-Reset`.
- **Database copy (Odoo.sh staging):** neutralization clears the token, sets the project to not connected and empties the outbox.
  The cron skips unconnected projects, so a staging copy never writes in the customer repository.

## Decisions taken

| Decision | Chosen option | Reason |
|---|---|---|
| Storage of processes | `processes/<code>/process.json`, read through the REST API (git tree + blobs) | Changed during implementation (2026-12-22): one transport for everything, conditional requests (CA14), no `git` subprocess or checkout folder; the library format is kept. |
| When an issue goes to GitHub | When it leaves *Draft* (**Send**) | Changed during implementation: in the base module *Draft* is the reporter's local draft. |
| Removed steps | Archived through a new `active` field on `business.process.step` | The base model has no `active` field; deleting would lose the step tests. |
| Storage of issues | GitHub Issues in the same repository | Native comments, labels and notifications; Terrabit already tracks bugs in GitHub issues. |
| Storage of tests | One JSON file per test, Contents API | One file per test avoids conflicts between testers. |
| Local copy | Yes, all synchronized records are normal Odoo records | GitHub cannot be queried for lists, filters and pivots; same pattern as `terrabit_helpdesk_connector`. |
| Attachments | Committed under `attachments/<issue>/`, linked in the comment | The GitHub API cannot upload files to issues. |
| Author identity | One GitHub identity per project; the Odoo user name is written in the text | Customer users have no GitHub accounts. |
| Repository per | One repository per `business.project` (presumed) | A customer with two projects keeps them separate; cheap to change. |
| Sync trigger | Cron every 15 minutes + **Sync now** button (presumed) | Conditional requests make frequent polling cheap; webhooks are out of scope. |
| Project creation | The project is created by hand, then linked (presumed) | No `project.json` format to define in v1. |
| Role of the module | One module, role per project: *Publisher* (Terrabit) and *Subscriber* (customer); issues two-way on both | Decided by the user (D1): Terrabit does not edit JSON by hand and sees the tests in Odoo. |
| Authentication | Fine-grained personal access token, limited to the repository | Decided by the user (D2); GitHub App later. |
| Customer rights on issues | Create, comment, close, reopen; other states set by Terrabit | Decided by the user (D3): the state in GitHub shows who did what. |
| Tests written to the repository | Only *User Acceptance* | Decided by the user (D4): internal tests stay in the Terrabit database. |
| Neutralization | `data/neutralize.sql` clears the token, sets *Not connected* and empties the outbox; the cron skips unconnected projects | Same as `terrabit_helpdesk_connector`. |

## Open decisions

None: D1–D4 answered on 2026-12-22 and moved to *Decisions taken*.

## Out of scope

- Webhooks from GitHub (near real-time sync); proposal for a next version.
- Editing processes or steps in the customer database.
- Other git hosts (GitLab, Bitbucket) and the GitHub App authentication.
- Synchronizing projects, developments, migrations and handover documents.
- Mapping customer users to GitHub accounts.
- Storing the data in an external database (PostgreSQL FDW is not available on Odoo.sh).
