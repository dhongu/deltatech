# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import SUPERUSER_ID, api
from odoo.tools import parse_version


def migrate(cr, version):
    # Rack/Row/Shelf/Case are now shown only with "Show manual location fields".
    # Before, the setting had no effect and the fields were always visible: keep them
    # visible on existing databases by enabling the setting (it can be turned off).
    # A database coming from 19.0.2.10.8 or later had this already done: the current
    # setting is the choice of the user.
    if version.startswith("19.0.") and parse_version(version) >= parse_version("19.0.2.10.8"):
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    group = env.ref("deltatech_stock_inventory.group_show_manual_location_fields", raise_if_not_found=False)
    if group:
        env.ref("base.group_user").write({"implied_ids": [(4, group.id)]})
