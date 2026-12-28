# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Etichete de raft" (RO) și pentru readme/USAGE.md (EN), pe compania
# „Demo Magazin SRL". Scenariul: magazinul „Magazin Centru" pornit cu etichetele corecte; cana trece
# de la 35,00 la 39,00 lei, termosul intră în promoție (79,00 -> 69,00 lei), iar ceainicul primește alt nume.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_price_change_label,l10n_ro \
#       --test-tags=/deltatech_price_change_label:TestLabelQueueScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestLabelQueueScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_price_change_label"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Magazin SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in ("sales_team.group_sale_manager", "stock.group_stock_manager", "product.group_product_pricelist"):
            group = env.ref(xmlid)
            env.user.group_ids = [Command.link(group.id)]
            admin.group_ids = [Command.link(group.id)]
        admin.name = "Ioana Marin"
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Magazin Centru", "code": "MAG"})
        categ = env["product.category"].create({"name": "Menaj"})
        tax = cls.company_data["default_tax_sale"]

        def product(name, code, price):
            tmpl = env["product.template"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "is_storable": True,
                    "list_price": price,
                    "categ_id": categ.id,
                    "taxes_id": [Command.set(tax.ids)],
                    "company_id": company.id,
                }
            )
            env["stock.quant"]._update_available_quantity(tmpl.product_variant_id, warehouse.lot_stock_id, 10)
            return tmpl

        cana = product("Cană ceramică 350 ml", "CAN-350", 35.0)
        termos = product("Termos inox 0,5 l", "TRM-050", 79.0)
        ceainic = product("Ceainic 1 l", "CEA-001", 65.0)
        product("Set lingurițe (6 buc.)", "LNG-006", 24.0)
        pricelist = env["product.pricelist"].create(
            {"name": "Prețuri magazin", "company_id": company.id, "currency_id": company.currency_id.id}
        )
        cls.shop = env["product.label.shop"].create(
            {
                "name": "Magazin Centru",
                "company_id": company.id,
                "warehouse_id": warehouse.id,
                "location_ids": [Command.set(warehouse.lot_stock_id.ids)],
                "categ_ids": [Command.set(categ.ids)],
                "pricelist_id": pricelist.id,
                "lang": "ro_RO",
            }
        )
        cls.shop.action_start()
        cls._process()
        cana.list_price = 39.0
        ceainic.with_context(lang="ro_RO").name = "Ceainic sticlă 1 l"
        env["product.pricelist.item"].create(
            {
                "pricelist_id": pricelist.id,
                "applied_on": "1_product",
                "product_tmpl_id": termos.id,
                "compute_price": "fixed",
                "fixed_price": 69.0,
            }
        )
        cls._process()
        cls.lines = env["product.label.queue"].search([("shop_id", "=", cls.shop.id), ("state", "=", "to_print")])
        cls.act_shop = env.ref("deltatech_price_change_label.action_product_label_shop").id
        cls.act_queue = env.ref("deltatech_price_change_label.action_product_label_queue").id
        env.flush_all()

    @classmethod
    def _process(cls):
        while cls.env["product.label.change"]._process_batch()[1]:
            pass

    def _shots(self):
        action = self.lines.action_print_labels()
        wizard = self.env["product.product.label"].with_context(**action["context"]).create({})
        queue_list = {"url": f"action={self.act_queue}&view_type=list", "wait": ".o_list_view .o_data_row"}
        return [
            {
                "url": f"action={self.act_shop}&id={self.shop.id}&model=product.label.shop&view_type=form",
                "name": "05_magazin_etichete.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='pricelist_id']", "button[name='action_view_queue']"],
            },
            {**queue_list, "name": "06_etichete_de_tiparit.png", "highlight": "td[name='reason']"},
            {
                **queue_list,
                "name": "07_asistent_din_coada.png",
                "click_btn": ".o_list_view thead .o_list_record_selector input",
                "wait_after": "button[name='action_print_labels']",
                "eval": "(async () => {"
                "document.querySelector(\"button[name='action_print_labels']\").click();"
                "await new Promise(r => setTimeout(r, 3000));"
                "document.activeElement && document.activeElement.blur();"
                "})()",
                "eval_wait": 1500,
                "highlight": ".modal button[name='print_labels']",
            },
            self.report_shot("deltatech_price_change_label.shelf_label", wizard, "08_etichete_din_coada.png"),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
