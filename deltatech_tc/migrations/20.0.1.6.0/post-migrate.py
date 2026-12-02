from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Group the jobs already in error: a station without its database left one per minute."""
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    jobs = env["deltatech.tc.job"].search([("state", "=", "error")], order="id")
    jobs._tc_group_errors()
