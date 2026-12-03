from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """The rule sits in noupdate data: rewrite its follower branch on existing databases."""
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    rule = env.ref("deltatech_sale_team.res_partner_personal_rule", raise_if_not_found=False)
    if rule and "message_follower_ids" in (rule.domain_force or ""):
        rule.domain_force = rule.domain_force.replace("message_follower_ids", "message_partner_ids")
