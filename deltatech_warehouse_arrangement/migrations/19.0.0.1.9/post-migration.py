from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    # the quant storehouse now follows the lot instead of the product default
    env = api.Environment(cr, SUPERUSER_ID, {})
    env.add_to_compute(env["stock.quant"]._fields["loc_storehouse_id"], env["stock.quant"].search([]))
    env["stock.quant"].flush_model(["loc_storehouse_id"])
