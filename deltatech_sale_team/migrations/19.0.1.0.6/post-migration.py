from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Restore the implied group wiped by the old (6, 0, ...) command."""
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    all_leads = env.ref("sales_team.group_sale_salesman_all_leads", raise_if_not_found=False)
    salesman = env.ref("sales_team.group_sale_salesman", raise_if_not_found=False)
    if all_leads and salesman:
        all_leads.implied_ids = [(4, salesman.id)]
