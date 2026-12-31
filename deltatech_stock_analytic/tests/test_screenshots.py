# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Linii analitice pe locațiile de stoc” — generate în timpul
# testelor, în limba RO (fișă) și EN (readme/USAGE.md).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_stock_analytic,deltatech_doc_screenshots \
#       --test-tags=/deltatech_stock_analytic:TestStockAnalyticScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


# acțiunea standard pornește cu filtre implicite (an fiscal, conturi de profit și pierdere): le scoatem
REMOVE_FACETS_JS = """async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    for (let i = 0; i < 5; i++) {
        const remove = document.querySelector(".o_searchview_facet .o_facet_remove");
        if (!remove) {
            break;
        }
        remove.click();
        await sleep(1200);
    }
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestStockAnalyticScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_stock_analytic"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write(
            {
                "group_ids": [
                    Command.link(env.ref("analytic.group_analytic_accounting").id),
                    Command.link(env.ref("stock.group_stock_multi_locations").id),
                ]
            }
        )
        cls.company_a = env.company
        cls.company_b = env["res.company"].create(
            {"name": "Depozit Nord SRL", "currency_id": env.company.currency_id.id}
        )
        admin.company_ids = [Command.link(cls.company_b.id)]
        cls.plan = env["account.analytic.plan"].create({"name": "Depozite"})
        Account = env["account.analytic.account"]
        cls.acc_src = Account.create(
            {"name": "Magazie centrală", "plan_id": cls.plan.id, "company_id": cls.company_a.id}
        )
        cls.acc_dst = Account.create(
            {"name": "Atelier producție", "plan_id": cls.plan.id, "company_id": cls.company_a.id}
        )
        cls.acc_src_b = Account.create({"name": "Raft Nord 1", "plan_id": cls.plan.id, "company_id": cls.company_b.id})
        cls.acc_dst_b = Account.create({"name": "Raft Nord 2", "plan_id": cls.plan.id, "company_id": cls.company_b.id})
        cls.product = env["product.product"].create(
            {
                "name": "Șurub M8x40",
                "default_code": "SUR-M8",
                "type": "consu",
                "is_storable": True,
                "standard_price": 2.5,
            }
        )
        cls.product.product_tmpl_id.update_field_translations("name", {"ro_RO": "Șurub M8x40", "en_US": "M8x40 screw"})
        cls.warehouse = env["stock.warehouse"].search([("company_id", "=", cls.company_a.id)], limit=1)
        stock = cls.warehouse.lot_stock_id
        Location = env["stock.location"]
        cls.loc_src = Location.create(
            {"name": "Magazie centrală", "usage": "internal", "location_id": stock.id, "analytic_id": cls.acc_src.id}
        )
        cls.loc_dst = Location.create(
            {"name": "Atelier producție", "usage": "internal", "location_id": stock.id, "analytic_id": cls.acc_dst.id}
        )
        env["stock.quant"]._update_available_quantity(cls.product, cls.loc_src, 100)
        cls.picking = cls._transfer(cls.warehouse, cls.loc_src, cls.loc_dst, 40, "WH/INT/00001")

        # compania B, validat cu compania A activă
        wh_b = env["stock.warehouse"].search([("company_id", "=", cls.company_b.id)], limit=1)
        stock_b = wh_b.lot_stock_id
        cls.loc_src_b = Location.create(
            {
                "name": "Raft Nord 1",
                "usage": "internal",
                "location_id": stock_b.id,
                "company_id": cls.company_b.id,
                "analytic_id": cls.acc_src_b.id,
            }
        )
        cls.loc_dst_b = Location.create(
            {
                "name": "Raft Nord 2",
                "usage": "internal",
                "location_id": stock_b.id,
                "company_id": cls.company_b.id,
                "analytic_id": cls.acc_dst_b.id,
            }
        )
        env["stock.quant"].with_company(cls.company_b)._update_available_quantity(cls.product, cls.loc_src_b, 50)
        cls.picking_b = cls._transfer(wh_b, cls.loc_src_b, cls.loc_dst_b, 10, "NORD/INT/00001")

    @classmethod
    def _transfer(cls, warehouse, src, dst, qty, name):
        company = warehouse.company_id
        picking = (
            cls.env["stock.picking"]
            .with_company(company)
            .create(
                {
                    "picking_type_id": warehouse.int_type_id.id,
                    "location_id": src.id,
                    "location_dest_id": dst.id,
                    "move_ids": [
                        Command.create(
                            {
                                "product_id": cls.product.id,
                                "product_uom_qty": qty,
                                "location_id": src.id,
                                "location_dest_id": dst.id,
                            }
                        )
                    ],
                }
            )
        )
        picking.name = name
        picking.action_confirm()
        picking.action_assign()
        picking.move_ids.write({"quantity": qty, "picked": True})
        # validat cu compania A activă (și B permisă): cazul #3589
        picking.with_context(allowed_company_ids=[cls.company_a.id, company.id]).with_company(
            cls.company_a
        ).button_validate()
        return picking

    def _shots(self):
        lines = f"action={self.env.ref('analytic.account_analytic_line_action_entries').id}&view_type=list"
        return [
            # 1. locația cu contul analitic
            {
                "url": f"id={self.loc_src.id}&model=stock.location&view_type=form",
                "name": "01_locatie_cont_analitic.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='analytic_id']"],
            },
            # 2. transferul efectuat
            {
                "url": f"id={self.picking.id}&model=stock.picking&view_type=form",
                "name": "02_transfer_validat.png",
                "wait": ".o_form_view",
                "highlight": [".o_statusbar_status .o_arrow_button_current"],
            },
            # 3. cele două linii analitice ale mișcării
            {
                "url": lines,
                "name": "03_elemente_analitice.png",
                "wait": ".o_list_view",
                "eval": REMOVE_FACETS_JS,
                "eval_wait": 1500,
                "highlight": [".o_data_row td[name='account_id']"],
            },
            # 4. liniile din compania mutării (B)
            {
                "url": lines,
                "name": "04_linii_compania_b.png",
                "wait": ".o_list_view",
                "eval": REMOVE_FACETS_JS,
                "eval_wait": 1500,
                "highlight": [".o_data_row td[name='account_id']"],
            },
        ]

    def _check(self):
        for picking, company in ((self.picking, self.company_a), (self.picking_b, self.company_b)):
            self.assertEqual(picking.state, "done")
            self.assertEqual(picking.move_ids.location_analytic_line_ids.company_id, company)
        self.env.flush_all()

    def _capture(self, **kwargs):
        self._check()
        shots = self._shots()
        self.capture_screenshots(shots[:3], viewport=(1600, 900), hide_systray=True, **kwargs)
        # ultima captură: compania B devine compania activă a utilizatorului
        self.env.ref("base.user_admin").company_id = self.company_b
        self.env.flush_all()
        self.capture_screenshots(shots[3:], viewport=(1600, 900), hide_systray=True, **kwargs)

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")
