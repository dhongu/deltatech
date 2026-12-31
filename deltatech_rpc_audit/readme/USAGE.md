The module works right after installation: the audit is on, no address is
ignored, and every external call is written at the `INFO` level under the logger
`odoo.rpc.audit`. It has no screens of its own; the result is in the server log.

### 1. Read the audit lines

Open the server log (on Odoo.sh: **Logs > odoo.log**; on a self-hosted server: the
log file) and filter on `odoo.rpc.audit`. Each external call gives one line:

```text
INFO mydb odoo.rpc.audit: RPC ip=127.0.0.1 db=mydb uid=2 model=res.partner method=search_count args=[[['is_company', '=', True]]] kwargs={}
INFO mydb odoo.rpc.audit: RPC ip=127.0.0.1 db=mydb uid=2 model=res.partner method=read args=[[1]] kwargs={'fields': ['name']} xff='203.0.113.7'
INFO mydb odoo.rpc.audit: RPC ip=127.0.0.1 service=common method=authenticate
```

- `ip`: the client address resolved by the server; `db`, `uid`: database and user id;
  `model`, `method`: what was called; `args`: the positional arguments, `kwargs`: the
  keyword arguments of `execute_kw` (such as `fields` or `limit`), each cut at 500
  characters. The old `execute` method has all its arguments under `args`.
- Calls on `/json/2/<model>/<method>` carry an extra `via=json2`. Lines without it come
  from the deprecated `/xmlrpc`, `/xmlrpc/2` or `/jsonrpc` endpoints: those are the
  integrations still to be moved to `/json/2`.
- An `X-Forwarded-For` header sent by the caller is only appended as `xff=...`.
- Service calls (authenticate, version, database operations) show only `service` and
  `method`.

### 2. Ignore noisy addresses

With developer mode on, go to **Settings > Technical > Parameters > System Parameters**
and create the key `rpc_audit.ignore_ips` with a comma-separated list of addresses
(health checks, monitoring). On a self-hosted server the config-file key
`rpc_audit_ignore_ips` works too; both lists are merged.

### 3. Turn the audit off without uninstalling

Set the System Parameter `rpc_audit.enabled` to `False` (works on Odoo.sh, no rebuild),
or the config-file key `rpc_audit_enabled = False`. Either one turns it off.

System Parameters are re-read at most once a minute. They apply to the `common` and
`db` service calls too (authenticate, version). Exception: on a multi-database server
without `dbfilter`, calls that name no database (such as `version`) follow only the
config-file keys.

Behind a reverse proxy, run the server with `proxy_mode` (always on for Odoo.sh), or
every call is logged with the proxy address.
