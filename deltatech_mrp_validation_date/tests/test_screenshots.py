# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Data validării pe comanda de producție", pe compania
# „Demo Mobilier SRL": în RO pentru fișă și în EN (static/description/en/) pentru readme/USAGE.md.
#
# Seedează produsul „Raft perete 80 cm" (listă de materiale: 1 blat + 2 console) și comenzi
# de producție a câte 10 bucăți; primele două au 6 bucăți produse:
# - prima rămâne confirmată: butonul Produce deschide întrebarea despre restanță;
# - a doua e finalizată cu restanță: comanda efectuată are data validării, restanța nu;
# - a treia e finalizată integral, apoi readusă în lucru (butonul Setează în curs, în captură);
# - a patra e duplicatul ciornă al comenzii efectuate.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_mrp_validation_date,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_mrp_validation_date:TestValidationDateScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestValidationDateScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_mrp_validation_date"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Mobilier SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [
            Command.link(env.ref("stock.group_stock_manager").id),
            Command.link(env.ref("mrp.group_mrp_manager").id),
        ]
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)

        def product(name, code, qty=0):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "is_storable": True}
            )
            if qty:
                env["stock.quant"]._update_available_quantity(prod, warehouse.lot_stock_id, qty)
            return prod

        shelf = product("Raft perete 80 cm", "RP-80")
        board = product("Blat stejar 80 cm", "BS-80", 50)
        bracket = product("Consolă metalică", "CM-01", 100)
        bom = env["mrp.bom"].create(
            {
                "product_tmpl_id": shelf.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "normal",
                "company_id": company.id,
                "bom_line_ids": [
                    Command.create({"product_id": board.id, "product_qty": 1}),
                    Command.create({"product_id": bracket.id, "product_qty": 2}),
                ],
            }
        )

        def production(done=6):
            order = env["mrp.production"].create(
                {"product_id": shelf.id, "bom_id": bom.id, "product_qty": 10, "user_id": admin.id}
            )
            order.action_confirm()
            order.action_assign()
            order.qty_producing = done
            order.set_qty_producing()
            return order

        cls.open_order = production()
        cls.done_order = production()
        res = cls.done_order.button_mark_done()
        wizard = env[res["res_model"]].with_context(**res["context"]).create({})
        wizard.action_backorder()
        cls.backorder = cls.done_order.production_group_id.production_ids - cls.done_order
        cls.reopened_order = production(done=10)
        cls.reopened_order.button_mark_done()
        cls.duplicate = cls.done_order.copy()
        env.flush_all()

    def _url(self, record):
        action = self.env.ref("mrp.mrp_production_action")
        menu = self.env.ref("mrp.menu_mrp_production_action")
        return f"action={action.id}&menu_id={menu.id}&model={record._name}&view_type=form&id={record.id}"

    def _shots(self):
        return [
            {
                "url": self._url(self.open_order),
                "name": "01_comanda_confirmata.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "highlight": ["label[for^='validation_date']", "button[name='button_mark_done']"],
            },
            {
                "url": self._url(self.open_order),
                "name": "02_intrebare_restanta.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='button_mark_done']",
                "wait_after": ".modal button[name='action_backorder']",
                "highlight": [".modal button[name='action_backorder']"],
                "settle": 2000,
            },
            {
                "url": self._url(self.done_order),
                "name": "03_comanda_efectuata.png",
                "wait": ".o_form_view",
                "highlight": ["label[for^='validation_date']"],
            },
            {
                "url": self._url(self.backorder),
                "name": "04_restanta_fara_data.png",
                "wait": ".o_form_view",
                "highlight": ["label[for^='validation_date']"],
            },
            {
                "url": self._url(self.reopened_order),
                "name": "05_readusa_in_lucru.png",
                "wait": "button[name='action_reset_to_progress']",
                "click_btn": "button[name='action_reset_to_progress']",
                "wait_after": "button[name='button_mark_done']",
                "highlight": ["label[for^='validation_date']"],
            },
            {
                "url": self._url(self.duplicate),
                "name": "06_duplicat_fara_data.png",
                "wait": ".o_form_view",
                "highlight": ["label[for^='validation_date']"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
