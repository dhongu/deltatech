from odoo import SUPERUSER_ID, api

OLD_LEAF = "('message_follower_ids', 'in', user.partner_id.ids)"
NEW_LEAF = "('message_partner_ids', 'in', user.partner_id.ids)"


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})

    # The old (6, 0, ...) command removed the standard implied group; (4, ...) does not bring it back.
    all_leads = env.ref("sales_team.group_sale_salesman_all_leads", raise_if_not_found=False)
    salesman = env.ref("sales_team.group_sale_salesman", raise_if_not_found=False)
    if all_leads and salesman and salesman not in all_leads.implied_ids:
        all_leads.implied_ids = [(4, salesman.id)]

    # The CSV updates only the standard access; the copies made with "Customize" and the records
    # protected from updates still have the old follower condition.
    accesses = (
        env["ir.access"]
        .with_context(active_test=False)
        .search([("model_id.model", "=", "res.partner"), ("domain", "like", "message_follower_ids")])
    )
    for access in accesses:
        if OLD_LEAF in access.domain:
            access.domain = access.domain.replace(OLD_LEAF, NEW_LEAF)
