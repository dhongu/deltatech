# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import TransactionCase, new_test_user


class StockChannelCommon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env["stock.warehouse"].create({"name": "Channel warehouse", "code": "CHW"})
        cls.stock = cls.warehouse.lot_stock_id
        Location = cls.env["stock.location"]
        cls.shelf_a, cls.shelf_b, cls.shop = Location.create(
            [{"name": name, "location_id": cls.stock.id, "usage": "internal"} for name in ("A", "B", "Shop")]
        )
        cls.shop_front = Location.create({"name": "Front", "location_id": cls.shop.id, "usage": "internal"})
        cls.online = cls._create_channel("Online", (cls.shelf_b, False), (cls.shelf_a, False))
        cls.retail = cls._create_channel("Shop", (cls.shop, True))
        cls.product = cls.env["product.product"].create({"name": "Channel product", "is_storable": True})
        cls.partner = cls.env["res.partner"].create({"name": "Channel customer"})
        cls.user = new_test_user(
            cls.env, "channel_user", groups="stock.group_stock_user,sales_team.group_sale_salesman_all_leads"
        )

    @classmethod
    def _create_channel(cls, name, *locations, **values):
        return cls.env["stock.channel"].create(
            {
                "name": name,
                "line_ids": [
                    Command.create({"location_id": location.id, "exclusive": exclusive, "sequence": index})
                    for index, (location, exclusive) in enumerate(locations)
                ],
                **values,
            }
        )

    @classmethod
    def _set_stock(cls, location, quantity, product=None, **kwargs):
        cls.env["stock.quant"]._update_available_quantity(product or cls.product, location, quantity, **kwargs)

    @classmethod
    def _create_order(cls, quantity, channel=None, product=None, **values):
        order = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "warehouse_id": cls.warehouse.id,
                "order_line": [
                    Command.create({"product_id": (product or cls.product).id, "product_uom_qty": quantity})
                ],
                **values,
            }
        )
        if channel is not None:
            order.stock_channel_id = channel
        return order

    def _reserved(self, picking):
        result = {}
        for line in picking.move_line_ids:
            result[line.location_id] = result.get(line.location_id, 0) + line.quantity
        return result
