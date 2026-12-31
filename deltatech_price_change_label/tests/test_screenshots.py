# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Etichete de raft din documentul de modificare preț", generate în
# timpul testelor: în RO pentru fișă și în EN pentru readme/USAGE.md, pe compania „Demo Magazin SRL"
# în RON.
#
# Scenariul din fișă: cana 35,00 -> 39,00 lei și termosul 79,00 -> 89,00 lei, cu TVA 21%, în
# documentul de modificare preț al depozitului Magazin Centru; apoi termosul 89,00 -> 79,00 lei în
# lista de prețuri „Promoții magazin", în documentul „În lista de prețuri" CLP000002.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_price_change_label,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    try:
        from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
    except ImportError:
        ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPriceChangeLabelScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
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
        admin.write({"company_ids": [(4, company.id)], "company_id": company.id})
        for xmlid in ("sales_team.group_sale_manager", "stock.group_stock_manager"):
            group = env.ref(xmlid)
            env.user.group_ids = [(4, group.id)]
            admin.group_ids = [(4, group.id)]
        env.flush_all()

        cls.warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.warehouse.write({"name": "Magazin Centru", "code": "MAG"})
        tax = cls.company_data["default_tax_sale"]

        def product(name, code, price):
            return env["product.template"].create(
                {
                    "name": name,
                    "default_code": code,
                    "barcode": False,
                    "type": "consu",
                    "list_price": price,
                    "taxes_id": [(6, 0, tax.ids)],
                    "company_id": company.id,
                }
            )

        cls.cana = product("Cană ceramică 350 ml", "CAN-350", 35.0)
        cls.termos = product("Termos inox 0,5 l", "TRM-050", 79.0)

        # doar scenariul fișei în jurnal (setup-ul comun schimbă și prețurile produselor lui)
        env["product.price.change.log"].search([]).unlink()
        cls.cana.list_price = 39.0
        cls.termos.list_price = 89.0

        cls.change = env["product.price.change"].create(
            {
                "type": "log",
                "use_product_template": True,
                "warehouse_id": cls.warehouse.id,
                "location_id": cls.warehouse.lot_stock_id.id,
            }
        )
        cls.change.action_load_price_changes()
        cls.change.action_confirm()

        cls.pricelist = env["product.pricelist"].create({"name": "Promoții magazin", "company_id": company.id})
        cls.pricelist_change = env["product.price.change"].create(
            {
                "type": "pricelist",
                "warehouse_id": cls.warehouse.id,
                "default_pricelist_id": cls.pricelist.id,
                "line_ids": [
                    Command.create(
                        {
                            "product_id": cls.termos.product_variant_id.id,
                            "pricelist_id": cls.pricelist.id,
                            "old_price": 89.0,
                            "new_price": 79.0,
                        }
                    )
                ],
            }
        )
        cls.pricelist_change.action_confirm()

        action = cls.change.action_print_labels()
        cls.wizard = env["product.product.label"].with_context(**action["context"]).create({})
        cls.act_change = env.ref("deltatech_price_change.action_deltatech_price_change").id

    def _shots(self):
        form = f"action={self.act_change}&id={self.change.id}&model=product.price.change&view_type=form"
        pricelist_form = (
            f"action={self.act_change}&id={self.pricelist_change.id}&model=product.price.change&view_type=form"
        )
        return [
            {
                "url": form,
                "name": "01_document_buton_etichete.png",
                "wait": ".o_form_view",
                "highlight": "button[name='action_print_labels']",
            },
            {
                "url": form,
                "name": "02_asistent_etichete.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_print_labels']",
                "wait_after": ".modal .o_form_view",
                "highlight": [
                    ".modal div[name='layout_id']",
                    ".modal div[name='pricelist_id']",
                    ".modal button[name='print_labels']",
                ],
                "eval": "document.activeElement && document.activeElement.blur()",
            },
            {
                "url": pricelist_form,
                "name": "03_asistent_lista_preturi.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_print_labels']",
                "wait_after": ".modal .o_form_view",
                "highlight": [".modal div[name='pricelist_id']", ".modal div[name='label_lines'] tr.o_data_row"],
                "eval": "document.activeElement && document.activeElement.blur()",
            },
            self.report_shot("deltatech_price_change_label.shelf_label", self.wizard, "04_etichete_raft.png"),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
