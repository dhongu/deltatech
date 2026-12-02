import json
import logging
import re
from datetime import timedelta
from urllib.parse import urlparse

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import SQL

_logger = logging.getLogger(__name__)

# A callback is a method name stored in the database, so it must never be able to
# reach arbitrary ORM methods (``unlink``, ``write``, ``sudo``...). Only methods
# carrying this prefix may be called back, which makes "callable from a job" an
# explicit, greppable property of the method rather than an accident.
CALLBACK_PREFIX = "_tc_"

ALLOWED_SCHEMES = ("http", "https")
ALLOWED_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD")
# HTTP methods whose repetition changes nothing on the device.
SAFE_HTTP_METHODS = ("GET", "HEAD")

# Queue tuning. Each value can be overridden with the ``ir.config_parameter`` of the
# same name (prefixed ``deltatech_tc.``); see ``_tc_param``.
DEFAULT_CLAIM_TIMEOUT_MINUTES = 15  # a claimed job without result is considered lost after this
DEFAULT_MAX_ATTEMPTS = 3  # offers of a retry-safe job before it is failed
DEFAULT_DONE_TTL_DAYS = 30
DEFAULT_DONE_TTL_HOURS = 0  # 0 = finished jobs follow DEFAULT_DONE_TTL_DAYS
DEFAULT_ERROR_TTL_DAYS = 90
DEFAULT_PENDING_TTL_HOURS = 0  # 0 = pending jobs never expire
# pg_query pages can be large (a synchronization reads thousands of them) and their data lives on
# in the callback's records: they go a few hours after they were processed
DEFAULT_PG_DONE_TTL_HOURS = 6

# pg_query: profile, query and key are plain names (the SQL itself is checked apart, by size)
PG_NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
PG_PAGE_SIZE_MAX = 10000
PG_SQL_MAX_BYTES = 100000  # the agent refuses longer SQL too


def error_code(job_type, error):
    """The part of a job error that decides whether two failures are "the same error".

    Plain function (no ORM) so the migration can compute it on raw rows; see
    :meth:`DeltatechTcJob._tc_error_code`.
    """
    error = error or ""
    if job_type == "pg_query":
        try:
            data = json.loads(error)
        except ValueError:
            data = None
        if isinstance(data, dict) and data.get("code") and data["code"] != "error":
            return str(data["code"])
    return " ".join(error.split())[:200]


def error_key(station_id, job_type, callback_model, callback_res_id, callback_method, error):
    """Grouping key of a job in error: station, job type, callback and error code."""
    return "|".join(
        str(part)
        for part in (
            station_id,
            job_type,
            callback_model or "",
            callback_res_id or 0,
            callback_method or "",
            error_code(job_type, error),
        )
    )


class DeltatechTcJob(models.Model):
    """A unit of work Terrabit Connect executes locally on behalf of a company.

    Cloud queue: Odoo creates ``pending`` jobs; the station claims them through
    ``/tc/poll`` (they become ``claimed``), runs them locally and reports back
    through ``/tc/result`` (``done``/``error``). Result processing is delegated
    to the :meth:`_process_result` hook, which feature modules extend per
    ``job_type``.

    Three job types ship here: ``ping`` (round-trip check), ``http_request``,
    which has the station call a device reachable only inside the customer's
    network, and ``pg_query``, which has the *Terrabit Connect PostgreSQL* agent run
    a read-only query (SQL from the calling module or a named file installed on the
    station) on a local PostgreSQL database, one page per job.
    Feature modules add device-specific types with ``selection_add`` on
    ``job_type``.
    """

    _name = "deltatech.tc.job"
    _description = "Terrabit Connect Job"
    _order = "id desc"

    name = fields.Char(compute="_compute_name")
    station_id = fields.Many2one("deltatech.tc.station", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    job_type = fields.Selection(
        selection=[
            ("ping", "Ping"),
            ("http_request", "HTTP request (LAN)"),
            ("pg_query", "PostgreSQL query (LAN)"),
        ],
        required=True,
        default="ping",
    )
    payload = fields.Text(help='Job parameters, JSON (e.g. {"zile": 30} or {"id": "..."}).')
    state = fields.Selection(
        [
            ("pending", "Pending"),
            ("claimed", "Claimed"),
            ("done", "Done"),
            ("error", "Error"),
        ],
        default="pending",
        required=True,
        index=True,
        copy=False,
    )
    result = fields.Text(copy=False)
    error = fields.Text(copy=False)
    claimed_at = fields.Datetime(readonly=True, copy=False)
    done_at = fields.Datetime(readonly=True, copy=False)
    attempt_count = fields.Integer(
        string="Attempts",
        readonly=True,
        copy=False,
        help="How many times the job was handed to the station. A retry-safe job whose "
        "result never arrives is offered again, up to the configured limit.",
    )
    callback_model = fields.Char(
        readonly=True,
        help="Model whose method is called once the station reports the response.",
    )
    callback_res_id = fields.Integer(
        readonly=True,
        help="Record the callback is executed on. 0 calls the method on the model.",
    )
    callback_method = fields.Char(
        readonly=True,
        help=f"Method invoked with the finished job. Must start with '{CALLBACK_PREFIX}'.",
    )
    error_repeat_count = fields.Integer(
        string="Repeats",
        default=1,
        readonly=True,
        copy=False,
        help="How many times the same error happened on this station for the same job type and "
        "callback. Only the latest such job is kept; the earlier ones are deleted.",
    )
    first_error_at = fields.Datetime(
        string="First error",
        readonly=True,
        copy=False,
        help="When the error repeated in this job happened for the first time.",
    )
    error_key = fields.Char(
        readonly=True,
        copy=False,
        index="btree_not_null",
        help="Station, job type, callback and error code: jobs in error with the same key are grouped.",
    )

    @api.depends("job_type")
    def _compute_name(self):
        for rec in self:
            label = dict(self._fields["job_type"].selection).get(rec.job_type, rec.job_type or "")
            rec.name = f"#{rec.id} {label}"

    @api.constrains("job_type", "payload")
    def _check_http_payload(self):
        for job in self.filtered(lambda j: j.job_type == "http_request"):
            payload = job.payload_dict()
            url = (payload.get("url") or "").strip()
            if not url:
                raise ValidationError(self.env._("An HTTP job needs a 'url' in its payload."))
            parsed = urlparse(url)
            if parsed.scheme not in ALLOWED_SCHEMES:
                raise ValidationError(
                    self.env._(
                        "Unsupported URL scheme %(scheme)s - only http and https are allowed.",
                        scheme=parsed.scheme or "(none)",
                    )
                )
            if not parsed.netloc:
                raise ValidationError(self.env._("The URL %(url)s has no host.", url=url))
            method = (payload.get("method") or "GET").upper()
            if method not in ALLOWED_METHODS:
                raise ValidationError(self.env._("Unsupported HTTP method %(method)s.", method=method))

    @api.constrains("job_type", "payload")
    def _check_pg_payload(self):
        for job in self.filtered(lambda j: j.job_type == "pg_query"):
            payload = job.payload_dict()
            sql = payload.get("sql")
            names = ("profile",) if sql else ("profile", "query")
            if sql and payload.get("key"):
                names += ("key",)
            for key in names:
                if not PG_NAME_RE.match(str(payload.get(key) or "")):
                    raise ValidationError(
                        self.env._(
                            "A PostgreSQL job needs a '%(key)s' made of letters, digits and underscores.",
                            key=key,
                        )
                    )
            if sql is not None and (
                not isinstance(sql, str) or not sql.strip() or len(sql.encode()) > PG_SQL_MAX_BYTES
            ):
                raise ValidationError(
                    self.env._(
                        "The SQL of a PostgreSQL job must be a non-empty text of at most %(max)s bytes.",
                        max=PG_SQL_MAX_BYTES,
                    )
                )
            if not isinstance(payload.get("params", {}), dict):
                raise ValidationError(self.env._("The 'params' of a PostgreSQL job must be an object."))
            page_size = payload.get("page_size", 1000)
            if not isinstance(page_size, int) or not 1 <= page_size <= PG_PAGE_SIZE_MAX:
                raise ValidationError(self.env._("The page size must be between 1 and %(max)s.", max=PG_PAGE_SIZE_MAX))

    @api.constrains("callback_method")
    def _check_callback_method(self):
        for job in self.filtered("callback_method"):
            if not job.callback_method.startswith(CALLBACK_PREFIX):
                raise ValidationError(
                    self.env._(
                        "The callback method %(method)s must start with '%(prefix)s'.",
                        method=job.callback_method,
                        prefix=CALLBACK_PREFIX,
                    )
                )

    def payload_dict(self):
        self.ensure_one()
        try:
            return json.loads(self.payload) if self.payload else {}
        except ValueError:
            return {}

    # ------------------------------------------------------------------
    # http_request: queue an HTTP call the station performs on the local network
    # ------------------------------------------------------------------
    @api.model
    def _tc_enqueue_http(
        self,
        station,
        url,
        method="GET",
        headers=None,
        body=None,
        timeout=30,
        callback=None,
        company=None,
    ):
        """Queue an HTTP call for the station to perform locally.

        Odoo runs in the cloud while the device (a sorting line, a scale, a PLC)
        answers only inside the customer's network. The station already polls
        Odoo, so routing the call through it keeps the direction outbound-only:
        no inbound port, no VPN, no fixed IP.

        **The allow-list of reachable hosts lives in the agent, not here.** Odoo
        says which URL it wants called; the workstation decides whether it is
        willing to call it. Anything else would turn a compromised Odoo account
        into a foothold inside the customer's network.

        :param callback: ``(record, method_name)`` invoked with the finished job
            once the station reports back. The name must start with ``_tc_``.
        :returns: the created job.
        """
        if not station:
            raise UserError(self.env._("No Terrabit Connect station given for the HTTP job."))
        vals = {
            "station_id": station.id,
            "company_id": (company or station.company_id or self.env.company).id,
            "job_type": "http_request",
            "payload": json.dumps(
                {
                    "url": url,
                    "method": (method or "GET").upper(),
                    "headers": headers or {},
                    "body": body,
                    "timeout": timeout,
                }
            ),
        }
        vals.update(self._tc_callback_vals(callback))
        return self.create(vals)

    @api.model
    def _tc_callback_vals(self, callback):
        """Validate ``(record, method_name)`` and return the job fields that store it."""
        if not callback:
            return {}
        record, method_name = callback
        if not method_name.startswith(CALLBACK_PREFIX):
            raise UserError(
                self.env._(
                    "The callback method %(method)s must start with '%(prefix)s'.",
                    method=method_name,
                    prefix=CALLBACK_PREFIX,
                )
            )
        if not hasattr(record, method_name):
            raise UserError(
                self.env._(
                    "%(model)s has no method %(method)s.",
                    model=record._name,
                    method=method_name,
                )
            )
        return {
            "callback_model": record._name,
            "callback_res_id": record.id if record else 0,
            "callback_method": method_name,
        }

    # ------------------------------------------------------------------
    # pg_query: one page of a named query on the customer's PostgreSQL
    # ------------------------------------------------------------------
    @api.model
    def _tc_enqueue_pg_query(
        self,
        station,
        profile,
        query=None,
        params=None,
        page_size=1000,
        follow=True,
        callback=None,
        company=None,
        after=None,
        page=0,
        sql=None,
        key=None,
    ):
        """Queue one page of a read-only query for a *Terrabit Connect PostgreSQL* station.

        Two forms:

        * ``sql`` (recommended): the SQL text lives in the calling module, with
          psycopg2-style ``%(name)s`` parameters bound by the station. Accepted only on
          a station profile with ``allow_sql`` (feature ``pg_sql:<profile>``, see
          :meth:`deltatech.tc.station._tc_has_pg_sql`). ``key`` names the column for
          keyset pagination; the SQL must then use ``%(after)s``, e.g.
          ``(%(after)s::text IS NULL OR code > %(after)s) ORDER BY code``.
        * ``query``: the name of a ``.sql`` file installed on the station.

        Either way the station runs one ``SELECT`` in a read-only transaction with a
        timeout, as a database user that should only be able to read what Odoo needs:
        that user's grants are the real boundary of what Odoo can read.

        The station answers with one page (``rows``, ``more``, ``next``); with
        ``follow`` the next page is queued automatically, after the callback of this
        one succeeded (see :meth:`_tc_enqueue_next_page`). Pages are retry-safe, so the
        callback must be idempotent.

        :param callback: ``(record, method_name)`` called with each finished page *and*
            with a failed one (check ``job.state``). The name must start with ``_tc_``.
        :returns: the created job (the first page).
        """
        if not station:
            raise UserError(self.env._("No Terrabit Connect station given for the PostgreSQL job."))
        if bool(sql) == bool(query):
            raise UserError(self.env._("A PostgreSQL job needs either a query name or SQL, not both."))
        payload = {
            "profile": profile,
            "params": params or {},
            "after": after,
            "page": page,
            "page_size": page_size,
            "follow": bool(follow),
        }
        if sql:
            payload.update({"sql": sql, "key": key})
        else:
            payload["query"] = query
        vals = {
            "station_id": station.id,
            "company_id": (company or station.company_id or self.env.company).id,
            "job_type": "pg_query",
            "payload": json.dumps(payload),
        }
        vals.update(self._tc_callback_vals(callback))
        return self.create(vals)

    def pg_rows(self):
        """The rows of a finished ``pg_query`` page (list of dicts)."""
        self.ensure_one()
        rows = self.response_dict().get("rows")
        return rows if isinstance(rows, list) else []

    def pg_error(self):
        """``{code, message}`` of a failed ``pg_query`` page (``{}`` when there is none).

        The agent reports machine-readable codes (``undefined_table``, ``timeout``,
        ``bad_params``...); a plain-text error (lost result, old agent) comes back as
        ``{"code": "error", "message": ...}``.
        """
        self.ensure_one()
        if not self.error:
            return {}
        try:
            data = json.loads(self.error)
        except ValueError:
            data = None
        if isinstance(data, dict) and data.get("code"):
            return data
        return {"code": "error", "message": self.error}

    def _tc_enqueue_next_page(self):
        """Queue the page after this one, when the station said there is more.

        Called by :meth:`_process_result` once the page callback succeeded. Same
        station, query, parameters and callback; ``after`` is the key of the last row
        (keyset pagination: no row repeated or skipped from the start of the chain).
        """
        self.ensure_one()
        payload = self.payload_dict()
        result = self.response_dict()
        if not (payload.get("follow") and result.get("more")):
            return self.browse()
        if result.get("next") is None:
            raise UserError(self.env._("The station reported more rows but no key to continue from."))
        callback = None
        if self.callback_method:
            target = self.env[self.callback_model]
            if self.callback_res_id:
                target = target.browse(self.callback_res_id).exists()
                if not target:
                    # nobody left to receive the next pages
                    return self.browse()
            callback = (target, self.callback_method)
        return self._tc_enqueue_pg_query(
            self.station_id,
            payload["profile"],
            payload.get("query"),
            sql=payload.get("sql"),
            key=payload.get("key"),
            params=payload.get("params") or {},
            page_size=payload.get("page_size") or 1000,
            follow=True,
            callback=callback,
            company=self.company_id,
            after=result["next"],
            page=(payload.get("page") or 0) + 1,
        )

    def response_dict(self):
        """The agent's answer to an ``http_request``: ``{status, headers, body, truncated}``.

        Returns an empty dict when there is no usable result yet, so callers can
        branch on ``status`` without guarding every access.
        """
        self.ensure_one()
        if not self.result:
            return {}
        try:
            data = json.loads(self.result)
        except ValueError:
            _logger.warning("Job %s: result is not valid JSON", self.id)
            return {}
        return data if isinstance(data, dict) else {}

    def response_json(self):
        """The response body parsed as JSON, or ``None`` if it is not JSON."""
        self.ensure_one()
        body = self.response_dict().get("body")
        if body in (None, ""):
            return None
        try:
            return json.loads(body)
        except (ValueError, TypeError):
            return None

    # ------------------------------------------------------------------
    # API used by the controller (called by Terrabit Connect)
    # ------------------------------------------------------------------
    @api.model
    def _tc_param(self, key, default):
        """Integer queue setting from ``ir.config_parameter`` ``deltatech_tc.<key>``.

        ``get_int`` already falls back to ``default`` for a missing or non-numeric value.
        """
        return max(0, self.env["ir.config_parameter"].sudo().get_int(f"deltatech_tc.{key}", default))

    def _tc_is_retry_safe(self):
        """May this job run a second time if its result was lost?

        The station keeps no record of what it already executed, so offering a lost
        job again means running it again. That is harmless for a ping or an HTTP
        ``GET``, and wrong for anything with an effect outside Odoo: a declaration
        uploaded to ANAF, a ``POST`` that moves a sorting line. Unknown types are
        therefore unsafe; feature modules extend this for their read-only types.
        """
        self.ensure_one()
        if self.job_type == "ping":
            return True
        if self.job_type == "http_request":
            return (self.payload_dict().get("method") or "GET").upper() in SAFE_HTTP_METHODS
        if self.job_type == "pg_query":
            # read-only on the station's side (READ ONLY transaction); the page callback is idempotent
            return True
        return False

    @api.model
    def _claim_for_station(self, station, limit=10):
        """Claim the pending jobs queued for this station and mark them ``claimed``.

        Jobs are addressed to one station (``station_id`` is required), so a
        station must never pick up the queue of another station of the same
        company: the payload may target a device only that workstation reaches.

        The claim locks the rows (``FOR UPDATE SKIP LOCKED``). A plain ``search``
        followed by ``write`` let two simultaneous polls read the same pending rows
        and both run the job: exactly what happens when a second workstation is
        installed by copying the profile, key included.
        """
        self._requeue_lost_jobs(station)
        self.flush_model(["station_id", "state"])
        self.env.cr.execute(
            SQL(
                """
                SELECT id FROM %s
                 WHERE station_id = %s AND state = 'pending'
                 ORDER BY id
                 LIMIT %s
                   FOR UPDATE SKIP LOCKED
                """,
                SQL.identifier(self._table),
                station.id,
                limit,
            )
        )
        jobs = self.sudo().browse(row[0] for row in self.env.cr.fetchall())
        for job in jobs:
            job.write(
                {
                    "state": "claimed",
                    "claimed_at": fields.Datetime.now(),
                    "attempt_count": job.attempt_count + 1,
                }
            )
        return jobs

    @api.model
    def _requeue_lost_jobs(self, station):
        """Deal with this station's jobs claimed long ago and never answered.

        Without this a job whose result was lost (agent restarted, network down
        between execution and ``/tc/result``) stayed ``claimed`` for ever, and so
        did the document waiting for it.

        * retry-safe job: back to ``pending``, so the next poll runs it again; after
          ``max_attempts`` offers it fails instead of looping;
        * any other job: left ``claimed``. It may well have run, and a late result
          must still be accepted. A manager decides, with the job's **Retry** button.
        """
        timeout = self._tc_param("claim_timeout_minutes", DEFAULT_CLAIM_TIMEOUT_MINUTES)
        if not timeout:
            return self.browse()
        stale = fields.Datetime.now() - timedelta(minutes=timeout)
        self.flush_model(["station_id", "state", "claimed_at"])
        self.env.cr.execute(
            SQL(
                """
                SELECT id FROM %s
                 WHERE station_id = %s AND state = 'claimed' AND claimed_at < %s
                 ORDER BY id
                   FOR UPDATE SKIP LOCKED
                """,
                SQL.identifier(self._table),
                station.id,
                stale,
            )
        )
        lost = self.sudo().browse(row[0] for row in self.env.cr.fetchall())
        max_attempts = self._tc_param("max_attempts", DEFAULT_MAX_ATTEMPTS) or DEFAULT_MAX_ATTEMPTS
        requeued = self.browse()
        for job in lost.filtered(lambda j: j._tc_is_retry_safe()):
            if job.attempt_count >= max_attempts:
                job.write(
                    {
                        "state": "error",
                        "done_at": fields.Datetime.now(),
                        "error": self.env._(
                            "No result from the station after %(count)s attempts. Check the station, then use Retry.",
                            count=job.attempt_count,
                        ),
                    }
                )
                job._tc_notify_error()
            else:
                job.write({"state": "pending", "claimed_at": False})
                requeued |= job
        return requeued

    def action_retry(self):
        """Put the job back in the queue: after an error, or when it is stuck ``claimed``.

        For a job that is not retry-safe this runs it again on the station, which is
        the point of doing it by hand. Hence no ``sudo``: only whoever may write jobs
        (the Terrabit Connect manager) can do it, including over RPC.
        """
        self.check_access("write")
        self.filtered(lambda j: j.state in ("error", "claimed")).write(
            {
                "state": "pending",
                "result": False,
                "error": False,
                "claimed_at": False,
                "done_at": False,
                "attempt_count": 0,
                "error_repeat_count": 1,
                "first_error_at": False,
                "error_key": False,
            }
        )
        return True

    @api.model
    def _gc_jobs(self):
        """Hourly cleanup (cron): old finished jobs go, stale pending ones may expire.

        Results can carry documents (an SPV download, an HTTP body) and the table
        otherwise only grows. ``pg_query`` pages go after a few hours: their data is
        already in the records of the callback, and a synchronization reads thousands
        of them. Errors are kept longer: they are the trace of a real problem.
        Expiring pending jobs is off by default, so a declaration queued on Friday for
        a workstation switched off until Monday still goes through.
        """
        now = fields.Datetime.now()
        done_days = self._tc_param("done_ttl_days", DEFAULT_DONE_TTL_DAYS)
        done_hours = self._tc_param("done_ttl_hours", DEFAULT_DONE_TTL_HOURS)
        error_days = self._tc_param("error_ttl_days", DEFAULT_ERROR_TTL_DAYS)
        pending_hours = self._tc_param("pending_ttl_hours", DEFAULT_PENDING_TTL_HOURS)
        Job = self.sudo().with_context(active_test=False)
        expired = Job.browse()
        if pending_hours:
            expired = Job.search(
                [("state", "=", "pending"), ("create_date", "<", now - timedelta(hours=pending_hours))]
            )
            expired.write(
                {
                    "state": "error",
                    "done_at": now,
                    "error": self.env._(
                        "No station picked the job up within %(hours)s hours - expired.",
                        hours=pending_hours,
                    ),
                }
            )
        old = Job.browse()
        pg_hours = self._pg_done_ttl_hours()
        if pg_hours:
            old |= Job.search(
                [
                    ("job_type", "=", "pg_query"),
                    ("state", "=", "done"),
                    ("done_at", "<", now - timedelta(hours=pg_hours)),
                ]
            )
        # finished jobs: in hours when ``done_ttl_hours`` is set, else in days
        done_ttl = timedelta(hours=done_hours) if done_hours else timedelta(days=done_days)
        for state, ttl in (("done", done_ttl), ("error", timedelta(days=error_days))):
            if not ttl:
                continue
            limit = now - ttl
            # jobs finished before `done_at` existed on every path count from their creation
            old |= Job.search(
                [
                    ("state", "=", state),
                    "|",
                    ("done_at", "<", limit),
                    "&",
                    ("done_at", "=", False),
                    ("create_date", "<", limit),
                ]
            )
        count = len(old)
        old.unlink()
        _logger.info("Terrabit Connect queue cleanup: %s jobs deleted, %s expired.", count, len(expired))
        return True

    @api.model
    def _pg_done_ttl_hours(self):
        """Hours a finished ``pg_query`` page is kept; ``0`` = like the other finished jobs.

        ``pg_done_ttl_hours`` wins; else ``pg_done_ttl_days`` (before 20.0.1.5.0) counts when it is
        set, ``0`` included (it meant: no early deletion); else the default.
        """
        params = self.env["ir.config_parameter"].sudo()
        for key, factor in (("pg_done_ttl_hours", 1), ("pg_done_ttl_days", 24)):
            value = (params.get_str(f"deltatech_tc.{key}") or "").strip()
            if value:
                try:
                    return max(0, int(value)) * factor
                except ValueError:
                    continue
        return DEFAULT_PG_DONE_TTL_HOURS

    def _store_result(self, status, result=None, error=None):
        """Record the result reported by the station and trigger processing."""
        self.ensure_one()
        if status == "done":
            self.sudo().write(
                {
                    "state": "done",
                    "result": result or "",
                    "error": False,
                    "done_at": fields.Datetime.now(),
                }
            )
            try:
                self.sudo()._process_result()
            except Exception as exc:  # noqa: BLE001 - a processing error must not break the response
                _logger.exception("Processing result of job %s failed", self.id)
                self.sudo().write({"state": "error", "error": str(exc)[:4000]})
                self.sudo()._tc_group_errors()
        else:
            self.sudo().write({"state": "error", "error": error or "", "done_at": fields.Datetime.now()})
            self.sudo()._tc_group_errors()
            self.sudo()._tc_notify_error()
        return True

    def _tc_error_code(self):
        """What makes two failures of the same job "the same error".

        A ``pg_query`` agent error has a machine-readable code (``connect_failed``,
        ``query_failed``...), whose message varies (timestamps, addresses); anything
        else (a plain-text agent error, a failing callback) is compared by its text,
        whitespace collapsed, first 200 characters.
        """
        self.ensure_one()
        return error_code(self.job_type, self.error)

    def _tc_error_key(self):
        self.ensure_one()
        return error_key(
            self.station_id.id,
            self.job_type,
            self.callback_model,
            self.callback_res_id,
            self.callback_method,
            self.error,
        )

    def _tc_group_errors(self):
        """Keep only the latest job of a repeated error, with a counter and the first occurrence.

        A station that can not reach its database (VPN down) fails every scheduled job
        the same way: one job in error per minute, kept for ``error_ttl_days``. The job
        in error absorbs the earlier jobs in error with the same key (station, job type,
        callback and error code, see :meth:`_tc_error_key`): it adds up their
        ``error_repeat_count``, takes the earliest ``first_error_at`` and deletes them,
        so "failing since X, N times" stays visible on one record. A different error
        code stays apart. ``deltatech_tc.group_errors = 0`` turns grouping off.
        """
        grouping = self._tc_param("group_errors", 1)
        for job in self.filtered(lambda j: j.state == "error"):
            vals = {"first_error_at": job.first_error_at or job.done_at or fields.Datetime.now()}
            if grouping:
                key = job._tc_error_key()
                vals["error_key"] = key
                previous = self.sudo().search([("error_key", "=", key), ("state", "=", "error"), ("id", "!=", job.id)])
                if previous:
                    vals["error_repeat_count"] = job.error_repeat_count + sum(previous.mapped("error_repeat_count"))
                    vals["first_error_at"] = min(
                        [vals["first_error_at"]] + [p.first_error_at or p.done_at or p.create_date for p in previous]
                    )
                    previous.unlink()
            job.sudo().write(vals)
        return True

    def _process_result(self):
        """Turn the station's result into business records.

        Handles the callback of finished ``http_request`` and ``pg_query`` jobs and
        queues the next ``pg_query`` page; feature modules
        (ANAF messages, fiscal, labels) extend this per ``job_type``.

        A failing callback is deliberately left to propagate: ``_store_result``
        catches it and flips the job to ``error`` with the message, so swallowing
        it here would hide a real failure.
        """
        for job in self.filtered(lambda j: j.job_type in ("http_request", "pg_query")):
            job._tc_run_callback()
        for job in self.filtered(lambda j: j.job_type == "pg_query"):
            job._tc_enqueue_next_page()
        return True

    def _tc_run_callback(self):
        """Call the job's callback, if any, with the job."""
        self.ensure_one()
        if not self.callback_method:
            return
        target = self.env[self.callback_model]
        if self.callback_res_id:
            target = target.browse(self.callback_res_id).exists()
            if not target:
                _logger.warning(
                    "Job %s: callback target %s,%s no longer exists",
                    self.id,
                    self.callback_model,
                    self.callback_res_id,
                )
                return
        # re-checked at call time: the stored value could have been tampered with
        if not self.callback_method.startswith(CALLBACK_PREFIX):
            raise UserError(
                self.env._(
                    "Refusing to call %(method)s - callbacks must start with '%(prefix)s'.",
                    method=self.callback_method,
                    prefix=CALLBACK_PREFIX,
                )
            )
        getattr(target, self.callback_method)(self)

    def _tc_notify_error(self):
        """Tell the callback of a failed ``pg_query`` page, so the business record that
        waits for the data (a sync request) can show the failure instead of waiting.

        A failing callback is only logged: the job is already in error.
        """
        for job in self.filtered(lambda j: j.job_type == "pg_query" and j.callback_method):
            try:
                with self.env.cr.savepoint():
                    job._tc_run_callback()
            except Exception:  # noqa: BLE001 - the job already carries the real error
                _logger.exception("Job %s: error callback failed", job.id)
