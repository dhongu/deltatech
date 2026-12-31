# ©  2026 Terrabit Solutions
# See README.rst file on addons root folder for license details

from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestKeepTypeValues(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids += cls.env.ref("sales_team.group_sale_manager") + cls.env.ref(
            "stock.group_stock_multi_warehouses"
        )
        cls.warehouse_user = cls.env["stock.warehouse"].create({"name": "WH User", "code": "WHU"})
        cls.warehouse_type = cls.env["stock.warehouse"].create({"name": "WH Type", "code": "WHT"})
        cls.salesman_partner = cls.env["res.users"].create(
            {
                "name": "Salesman Partner",
                "login": "salesman_partner_rt",
                "group_ids": [(6, 0, cls.env.ref("sales_team.group_sale_salesman").ids)],
            }
        )
        cls.salesman_type = cls.env["res.users"].create(
            {
                "name": "Salesman Type",
                "login": "salesman_type_rt",
                "group_ids": [(6, 0, cls.env.ref("sales_team.group_sale_salesman").ids)],
            }
        )
        cls.salesman_partner.property_warehouse_id = cls.warehouse_user
        cls.partner = cls.env["res.partner"].create({"name": "Customer RT", "user_id": cls.salesman_partner.id})
        cls.so_type = cls.env["record.type"].create(
            {
                "name": "Sale WH Type",
                "model": "sale.order",
                "default_values_ids": [
                    (
                        0,
                        0,
                        {"field_name": "warehouse_id", "field_value": str(cls.warehouse_type.id), "field_type": "id"},
                    ),
                    (0, 0, {"field_name": "user_id", "field_value": str(cls.salesman_type.id), "field_type": "id"}),
                ],
            }
        )

    def test_type_then_customer_keeps_type_values(self):
        with Form(self.env["sale.order"]) as order_form:
            order_form.so_type = self.so_type
            self.assertEqual(order_form.warehouse_id, self.warehouse_type)
            order_form.partner_id = self.partner
            self.assertEqual(order_form.user_id, self.salesman_type)
            self.assertEqual(order_form.warehouse_id, self.warehouse_type)
        order = order_form.save()
        self.assertEqual(order.warehouse_id, self.warehouse_type)
        self.assertEqual(order.user_id, self.salesman_type)

    def test_without_type_standard_recompute(self):
        with Form(self.env["sale.order"]) as order_form:
            order_form.partner_id = self.partner
            self.assertEqual(order_form.user_id, self.salesman_partner)
            self.assertEqual(order_form.warehouse_id, self.warehouse_user)
