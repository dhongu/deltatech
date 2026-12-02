import logging

from odoo.addons.deltatech_tc.models.deltatech_tc_job import error_key

_logger = logging.getLogger(__name__)

CHUNK = 10000


def migrate(cr, version):
    """Group the jobs already in error: a station without its database left one per minute.

    Same rule as ``deltatech.tc.job._tc_group_errors``, done in bulk (one read, then
    chunked ``UPDATE`` / ``DELETE``): the table can hold over a hundred thousand such jobs.
    The latest job of each key is kept with the count and the first occurrence.
    """
    if not version:
        return
    cr.execute("SELECT value FROM ir_config_parameter WHERE key = 'deltatech_tc.group_errors'")
    row = cr.fetchone()
    if row and row[0].strip() == "0":
        return  # grouping turned off: keep every job in error
    cr.execute(
        """
        SELECT id, station_id, job_type, callback_model, callback_res_id, callback_method, error,
               COALESCE(done_at, create_date)
          FROM deltatech_tc_job
         WHERE state = 'error'
         ORDER BY id
        """
    )
    groups = {}
    for job_id, station_id, job_type, cb_model, cb_res_id, cb_method, error, at in cr.fetchall():
        key = error_key(station_id, job_type, cb_model, cb_res_id, cb_method, error)
        groups.setdefault(key, []).append((job_id, at))
    keep, drop = [], []
    for key, jobs in groups.items():
        dates = [at for _id, at in jobs if at]
        keep.append((jobs[-1][0], key, len(jobs), min(dates) if dates else None))
        drop.extend(job_id for job_id, _at in jobs[:-1])
    for i in range(0, len(keep), CHUNK):
        chunk = keep[i : i + CHUNK]
        cr.execute(
            """
            UPDATE deltatech_tc_job j
               SET error_key = v.key, error_repeat_count = v.cnt, first_error_at = v.first_at
              FROM unnest(%s::int[], %s::varchar[], %s::int[], %s::timestamp[]) AS v(id, key, cnt, first_at)
             WHERE j.id = v.id
            """,
            (
                [k[0] for k in chunk],
                [k[1] for k in chunk],
                [k[2] for k in chunk],
                [k[3] for k in chunk],
            ),
        )
    for i in range(0, len(drop), CHUNK):
        cr.execute("DELETE FROM deltatech_tc_job WHERE id = ANY(%s)", (drop[i : i + CHUNK],))
    _logger.info(
        "deltatech_tc: %s jobs in error grouped into %s, %s deleted", len(keep) + len(drop), len(keep), len(drop)
    )
