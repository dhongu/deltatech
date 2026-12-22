# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    delivery_state = fields.Selection(
        [
            ("draft", "Draft"),
            ("ready_in_warehouse", "Ready in warehouse"),  # coletul este in depozit
            ("pre_advice", "Pre advice"),  # awb generat
            ("in_transit", "In Transit"),  # colet ridicat de curier defi a fsot facuta expedierea
            ("in_warehouse", "In Carrier Warehouse"),  # colet in depozitul curierului
            ("in_delivery", "In delivery"),  # coletul este in livrare
            ("delivered", "Delivered"),  # coletul a fost livrat
            ("refused", "Refused"),  # coletul a fost refuzat
            # ("return_by_sender", "Return by Sender"),  # coletul a fost returnat la cererea expeditorului
            # ("cancelled", "Cancelled"),  # coletul a fost anulat
        ],
        string="Delivery State",
        default="draft",
        readonly=False,
        tracking=True,
    )
    available_state = fields.Selection(
        [
            ("unavailable", "Unavailable"),
            ("partially", "Partially available"),
            ("available", "Available"),
        ],
        default=False,
        store=True,
        compute="_compute_state",
    )

    # Validating a transfer no longer writes `delivery_state = delivered` when no
    # carrier is found. That test read an unfinished transfer as a finished
    # delivery: with a shipping integration at `rate` level the operator
    # validates first and sends to the shipper afterwards, so `carrier_id` is
    # empty on both the picking and the order for as long as the shipping wizard
    # takes, and the parcel went to `delivered` — pushing the order to its
    # delivered phase — while the label was still being printed. The two cases
    # (a transfer that will never have a carrier, and one that does not have it
    # *yet*) are indistinguishable at validation time; what separates them is
    # whether an AWB shows up afterwards. The delivery status cron in
    # `deltatech_delivery` therefore marks the carrier-less transfers as
    # delivered once a grace period has passed without one.

    @api.depends("move_type", "move_ids.state", "move_ids.picking_id", "postponed")
    def _compute_state(self):
        # the postponed transfers are put in Waiting by deltatech_picking_postponed
        res = super()._compute_state()
        picking_in_progress = self.filtered(lambda p: p.state in ["assigned", "waiting", "confirmed"])
        remaining = self - picking_in_progress
        for picking in picking_in_progress:
            move_state = picking.move_ids._get_relevant_state_among_moves()
            map_state = {"assigned": "available", "partially_available": "partially"}
            picking.available_state = map_state.get(move_state, "unavailable")

        remaining.available_state = False
        return res
