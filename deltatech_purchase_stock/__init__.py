# ©  2015-2022 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from . import models


def post_init_hook(env):
    """Flag the draft orders that already hold replenishment lines.

    Without it, the replenishment orders opened before the installation are no
    longer found by the buy rule, which opens new orders instead of completing them.
    """
    # a replenishment order has the source documents of its needs as origin (reordering rule,
    # sale order); the reordering rule of a line may be gone (manual rules are deleted once used)
    orders = env["purchase.order"].search(
        [
            ("state", "=", "draft"),
            "|",
            "|",
            ("origin", "!=", False),
            ("order_line.orderpoint_id", "!=", False),
            ("order_line.move_dest_ids", "!=", False),
        ]
    )
    orders.write({"from_replenishment": True})
