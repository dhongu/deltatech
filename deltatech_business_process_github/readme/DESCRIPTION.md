Share an implementation project between Terrabit and the customer through a private GitHub
repository. Each Odoo database keeps a normal, synchronized copy of the data, so lists,
filters, pivots and reports work as usual. The module runs on Odoo.sh.

**Key features**

- **One repository per project.** The project gets a **GitHub** tab with the repository, the
  role and a fine-grained access token, plus **Connect** and **Sync now** buttons.
- **Two roles.** In the Terrabit database the project is the *Publisher*: it publishes the
  processes and receives the customer tests. In the customer database it is the *Subscriber*:
  it receives the processes and sends the UAT tests. Issues go both ways.
- **Processes and steps** are published as `processes/<code>/process.json`, in the format of
  the process library. In the customer database they are read-only. A step removed from the
  repository is archived, not deleted.
- **UAT tests**: when the customer closes a User Acceptance test, the results, observations and
  tester of every step are written to `tests/<project>-<key>.json`. Terrabit sees the test,
  read-only, in its own project.
- **Issues** become GitHub issues with `bp:` labels for state, severity, category, process
  and step. Chatter messages and GitHub comments are exchanged, with the author name, and the
  files attached to a message are stored under `attachments/`. Internal notes stay in Odoo.
- On a Subscriber project, Terrabit sets the states *Allocated*, *Solved* and *In Test*.
  The customer creates, comments, closes and reopens issues.
- **Reliable**: every write goes through an outbox. When GitHub is unreachable, the write is
  retried by the cron every 15 minutes, and a lost confirmation never creates a duplicate.
- **Cheap**: the sync uses conditional requests, so an unchanged repository does not consume
  the GitHub rate limit.
- **Safe copies**: on an Odoo.sh staging build, or after `odoo-bin neutralize`, the tokens
  and the pending writes are removed, so a copy never writes in the customer repository.
