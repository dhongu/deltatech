# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestLiveWallTour(HttpCase):
    def test_live_wall_tour(self):
        """CA4, CA7, CA8: a confirmed order is celebrated, then the figures change on the page."""
        self.env.company.live_wall_monthly_target = 100000
        partner = self.env["res.partner"].create({"name": "Secret Customer"})
        product = self.env["product.product"].create({"name": "Wall Product", "taxes_id": False})
        self.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "client_order_ref": "LIVE-WALL-TOUR",
                "user_id": self.env.ref("base.user_admin").id,
                "order_line": [Command.create({"product_id": product.id, "price_unit": 4321})],
            }
        )
        self.start_tour("/odoo/sales-wall", "deltatech_sale_live_wall_tour", login="admin")
