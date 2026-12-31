# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Servicii pe transfer", în limba RO.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i l10n_ro,deltatech_picking_services,deltatech_doc_screenshots \
#       --test-tags=/deltatech_picking_services:TestPickingServicesScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPickingServicesScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_picking_services"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Depozit SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [
            Command.link(env.ref("stock.group_stock_manager").id),
            Command.link(env.ref("uom.group_uom").id),
        ]
        Product = env["product.product"]
        goods = Product.create({"name": "Cutie carton 40×30", "type": "consu", "is_storable": True})
        transport = Product.create({"name": "Transport", "type": "service"})
        handling = Product.create({"name": "Manipulare marfă", "type": "service"})
        vendor = env["res.partner"].create(
            {"name": "Frig Distribuție SRL", "country_id": env.ref("base.ro").id, "city": "Pitești"}
        )
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        ptype = warehouse.in_type_id
        cls.picking = env["stock.picking"].create(
            {
                "partner_id": vendor.id,
                "picking_type_id": ptype.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": goods.id,
                            "product_uom_qty": 100.0,
                            "uom_id": goods.uom_id.id,
                            "location_id": ptype.default_location_src_id.id,
                            "location_dest_id": ptype.default_location_dest_id.id,
                        }
                    )
                ],
                "picking_service_lines": [
                    Command.create(
                        {
                            "sequence": sequence,
                            "product_id": service.id,
                            "product_uom": service.uom_id.id,
                            "description_picking": service.name,
                            "product_uom_qty": qty,
                            "price_unit": price,
                        }
                    )
                    for sequence, (service, qty, price) in enumerate([(transport, 1.0, 350.0), (handling, 4.0, 60.0)])
                ],
            }
        )
        cls.picking.name = "DC/IN/00031"
        cls.picking.action_confirm()
        cls.duplicate = cls.picking.copy()
        cls.duplicate.name = "DC/IN/00032"
        env.flush_all()

    def test_capture_fise(self):
        action = self.env.ref("stock.action_picking_tree_all").id
        form = {
            "url": f"action={action}&id={self.picking.id}&model=stock.picking&view_type=form",
            "wait": ".o_form_view",
            "click_btn": "button[name='services']",
            "wait_after": "div[name='picking_service_lines'] tr.o_data_row",
            "settle": 2000,
        }
        lines = "div[name='picking_service_lines']"
        self.capture_screenshots(
            [
                dict(
                    form,
                    name="01_servicii_transfer.png",
                    highlight=["button[name='services']", f"{lines} a:has-text('Adăugă o linie')"],
                ),
                dict(
                    form,
                    name="02_total_servicii.png",
                    highlight=[f"{lines} tr.o_data_row td[name='price_subtotal']", f"{lines} tfoot .o_list_number"],
                ),
                dict(
                    form,
                    url=f"action={action}&id={self.duplicate.id}&model=stock.picking&view_type=form",
                    name="03_transfer_duplicat.png",
                    highlight=[lines],
                ),
            ],
            viewport=(1500, 900),
        )
