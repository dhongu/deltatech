## 20.0.1.0.0 (2026-12-22)

- Initial version: a private GitHub repository shared by the Terrabit (Publisher) and
  customer (Subscriber) databases. Processes and steps are published as `process.json` and
  are read-only at the customer. UAT test results are written as one file per test. Issues
  and their comments and attachments are exchanged with GitHub issues. Writes go through an
  outbox with retry, the sync uses conditional requests, and neutralization removes the
  tokens.
