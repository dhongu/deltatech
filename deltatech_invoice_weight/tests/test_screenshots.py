# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Greutatea totală pe comenzi și facturi",
# generate în RO (fișă) și EN (USAGE.md).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_invoice_weight,deltatech_doc_screenshots \
#       --test-tags=/deltatech_invoice_weight:TestInvoiceWeightScreenshots --stop-after-init
import unittest

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    try:
        from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
    except ImportError:
        ScreenshotCase = None

WEIGHT_FIELDS = ["div[name='weight_gross']", "div[name='weight_net']"]


@tagged("-at_install", "post_install", "fise_screenshots")
class TestInvoiceWeightScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_invoice_weight"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        # CUI cu cifra de control greșită: nu poate aparține unei firme reale, iar capturile
        # documentelor tipărite îl arată (în manual și pe Odoo Apps).
        company.partner_id.with_context(no_vat_validation=True).vat = "RO12345678"
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [(4, company.id)], "company_id": company.id})
        for xmlid in ("sales_team.group_sale_manager", "purchase.group_purchase_manager"):
            group = env.ref(xmlid)
            env.user.group_ids = [(4, group.id)]
            admin.group_ids = [(4, group.id)]

        cls.client = env["res.partner"].create({"name": "Alfa Construct SRL", "lang": "ro_RO"})
        cls.vendor = env["res.partner"].create({"name": "Beta Materiale SRL"})
        product = env["product.product"]
        cls.adeziv = product.create(
            {
                "name": "Adeziv gresie 25 kg",
                "type": "consu",
                "weight": 25.5,
                "l10n_ro_net_weight": 25.0,
                "list_price": 45.0,
                "standard_price": 30.0,
            }
        )
        cls.chit = product.create(
            {
                "name": "Chit rosturi 5 kg",
                "type": "consu",
                "weight": 5.2,
                "l10n_ro_net_weight": 5.0,
                "list_price": 28.0,
                "standard_price": 18.0,
            }
        )

        cls.so_initial = cls._sale_order(10)
        cls.so_changed = cls._sale_order(10)
        cls.so_changed.order_line[0].product_uom_qty = 20
        cls.so_manual = cls._sale_order(10)
        cls.so_manual.weight_gross = 340.0

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit central", "code": "DC"})
        cls.purchase = env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "picking_type_id": warehouse.in_type_id.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": p.id,
                            "product_qty": qty,
                            "price_unit": p.standard_price,
                            "date_planned": fields.Datetime.now(),
                        }
                    )
                    for p, qty in ((cls.adeziv, 40), (cls.chit, 20))
                ],
            }
        )

        cls.invoice = env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.client.id,
                "invoice_date": fields.Date.context_today(env["account.move"]),
                "invoice_line_ids": [
                    Command.create({"product_id": p.id, "quantity": qty, "price_unit": p.list_price})
                    for p, qty in ((cls.adeziv, 10), (cls.chit, 4))
                ],
            }
        )
        # eticheta taxei pe factura tipărită, în ambele limbi (planul de test are doar numele EN)
        for tax in cls.invoice.invoice_line_ids.tax_ids:
            tax.with_context(lang="en_US").invoice_label = f"VAT {tax.amount:g}%"
            tax.with_context(lang="ro_RO").invoice_label = f"TVA {tax.amount:g}%"
        cls.invoice.action_post()
        env.flush_all()

        cls.act_sale = env.ref("sale.action_quotations_with_onboarding").id
        cls.act_purchase = env.ref("purchase.purchase_rfq").id
        cls.act_invoice = env.ref("account.action_move_out_invoice_type").id
        cls.menu_invoice = env.ref("account.menu_finance").id
        cls.menu_sale = env.ref("sale.sale_menu_root").id
        cls.menu_purchase = env.ref("purchase.menu_purchase_root").id

    @classmethod
    def _sale_order(cls, qty):
        return cls.env["sale.order"].create(
            {
                "partner_id": cls.client.id,
                "order_line": [
                    Command.create({"product_id": cls.adeziv.id, "product_uom_qty": qty}),
                    Command.create({"product_id": cls.chit.id, "product_uom_qty": 4}),
                ],
            }
        )

    def _form(self, action, record, menu):
        return f"action={action}&menu_id={menu}&id={record.id}&model={record._name}&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._form(self.act_sale, self.so_initial, self.menu_sale),
                "name": "01_comanda_vanzare_greutate.png",
                "wait": ".o_form_view",
                "click_tab": "Weight",
                "highlight": WEIGHT_FIELDS,
            },
            {
                "url": self._form(self.act_sale, self.so_changed, self.menu_sale),
                "name": "02_comanda_vanzare_recalculata.png",
                "wait": ".o_form_view",
                "click_tab": "Weight",
                "highlight": WEIGHT_FIELDS,
            },
            {
                "url": self._form(self.act_sale, self.so_manual, self.menu_sale),
                "name": "03_corectie_manuala.png",
                "wait": ".o_form_view",
                "click_tab": "Weight",
                "highlight": "div[name='weight_gross']",
            },
            {
                "url": self._form(self.act_purchase, self.purchase, self.menu_purchase),
                "name": "04_comanda_achizitie_greutate.png",
                "wait": ".o_form_view",
                "click_tab": "Weight",
                "highlight": WEIGHT_FIELDS,
            },
            {
                "url": self._form(self.act_invoice, self.invoice, self.menu_invoice),
                "name": "05_factura_alte_informatii.png",
                "wait": ".o_form_view",
                "click_tab": "Other Info",
                "hide_fields": ["invoice_user_id"],
                "highlight": ["div[name='weight']", "div[name='weight_net']", "div[name='weight_package']"],
            },
            self.report_shot("account.report_invoice", self.invoice, "06_factura_pdf.png"),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.client.lang = "en_US"  # factura se tipărește în limba clientului
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")
