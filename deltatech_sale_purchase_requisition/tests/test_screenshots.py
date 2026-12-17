# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Cereri de ofertă către furnizori din oferta de vânzare", în RO
# (fișa) și EN (readme/USAGE.md).
#
# Seedează o ofertă a clientului Agro Prod SRL, cu o secțiune, două produse care se pot cumpăra
# și un serviciu care nu se cumpără, plus două cereri de ofertă deja legate de ea (doi
# furnizori), și o ofertă a clientului Terra Construct SRL doar cu serviciul, pentru blocajul
# „nicio linie eligibilă". Ultima captură e făcută ca agent de vânzări fără drepturi pe
# Achiziții, care nu vede butoanele modulului.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_sale_purchase_requisition,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_purchase_requisition:TestSalePurchaseRequisitionScreenshots \
#       --stop-after-init
import unittest

from odoo import Command
from odoo.tests import new_test_user, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSalePurchaseRequisitionScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_purchase_requisition"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="RO Company")
        env = cls.env
        ro = env.ref("base.ro")
        env.ref("base.user_admin").name = "Andrei Popescu"
        # agent de vânzări fără drepturi pe Achiziții (parola = login, pentru sesiunea de capturi)
        cls.salesman = new_test_user(
            env,
            login="maria.ionescu.rfq",
            name="Maria Ionescu",
            groups="base.group_user,sales_team.group_sale_salesman",
        )

        # TVA 21% explicit și fără poziție fiscală, ca în celelalte capturi deltatech
        tax_group = env["account.tax.group"].create({"name": "TVA 21%", "country_id": ro.id})
        sale_tax, purchase_tax = env["account.tax"].create(
            [
                {
                    "name": "TVA 21%",
                    "amount": 21.0,
                    "amount_type": "percent",
                    "type_tax_use": use,
                    "tax_group_id": tax_group.id,
                    "country_id": ro.id,
                }
                for use in ("sale", "purchase")
            ]
        )
        product_vals = {"taxes_id": [Command.set(sale_tax.ids)], "supplier_taxes_id": [Command.set(purchase_tax.ids)]}
        cls.panel, cls.inverter = env["product.product"].create(
            [
                {**product_vals, "name": "Panou fotovoltaic 450 W", "list_price": 690.0, "purchase_ok": True},
                {**product_vals, "name": "Invertor trifazat 10 kW", "list_price": 7900.0, "purchase_ok": True},
            ]
        )
        cls.service = env["product.product"].create(
            {
                **product_vals,
                "name": "Montaj și punere în funcțiune",
                "type": "service",
                "list_price": 3500.0,
                "purchase_ok": False,
            }
        )
        agro, terra, cls.vendor_a, cls.vendor_b = env["res.partner"].create(
            [
                {"name": "Agro Prod SRL", "country_id": ro.id},
                {"name": "Terra Construct SRL", "country_id": ro.id},
                {"name": "Solar Distribution SRL", "country_id": ro.id, "supplier_rank": 1},
                {"name": "Volt Trade SRL", "country_id": ro.id, "supplier_rank": 1},
            ]
        )
        pricelist = env["product.pricelist"].create(
            {"name": "Listă de prețuri RON", "currency_id": env.company.currency_id.id}
        )

        def line(product, qty):
            return Command.create(
                {"product_id": product.id, "product_uom_qty": qty, "tax_ids": [Command.set(sale_tax.ids)]}
            )

        common = {"pricelist_id": pricelist.id, "fiscal_position_id": False, "user_id": cls.salesman.id}
        cls.order = env["sale.order"].create(
            {
                **common,
                "partner_id": agro.id,
                "order_line": [
                    Command.create({"display_type": "line_section", "name": "Echipamente"}),
                    line(cls.panel, 20),
                    line(cls.inverter, 1),
                    Command.create({"display_type": "line_section", "name": "Servicii"}),
                    line(cls.service, 1),
                ],
            }
        )
        cls.order_service = env["sale.order"].create(
            {**common, "partner_id": terra.id, "order_line": [line(cls.service, 1)]}
        )

        # două cereri de ofertă deja create din oferta Agro Prod SRL, la furnizori diferiți
        def rfq(vendor, panel_price, inverter_price):
            return env["purchase.order"].create(
                {
                    "partner_id": vendor.id,
                    "quote_id": cls.order.id,
                    "origin": cls.order.name,
                    "user_id": env.ref("base.user_admin").id,
                    "fiscal_position_id": False,
                    "order_line": [
                        Command.create(
                            {
                                "product_id": product.id,
                                "product_qty": qty,
                                "price_unit": price,
                                "tax_ids": [Command.set(purchase_tax.ids)],
                            }
                        )
                        for product, qty, price in ((cls.panel, 20, panel_price), (cls.inverter, 1, inverter_price))
                    ],
                }
            )

        cls.rfq_a = rfq(cls.vendor_a, 520.0, 6200.0)
        cls.rfq_b = rfq(cls.vendor_b, 505.0, 6450.0)
        env.flush_all()

    def _form(self, record):
        return f"id={record.id}&model={record._name}&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._form(self.order),
                "name": "01_oferta_buton_creeaza_cdo.png",
                "wait": ".o_form_view button[name='action_create_rfq']",
                "full": True,
                "highlight": ["button[name='action_create_rfq']", "button[name='action_view_rfq']"],
            },
            {
                "url": self._form(self.order),
                "name": "02_cerere_oferta_precompletata.png",
                "wait": ".o_form_view button[name='action_create_rfq']",
                "click_btn": "button[name='action_create_rfq']",
                "wait_after": ".o_form_view div[name='partner_ref']",
                "full": True,
                "settle": 2500,
                "highlight": ["div[name='partner_id']"],
            },
            {
                "url": self._form(self.order),
                "name": "03_lista_cdo_legate.png",
                "wait": ".o_form_view button[name='action_view_rfq']",
                "click_btn": "button[name='action_view_rfq']",
                "wait_after": ".o_list_view .o_data_row",
                "settle": 2500,
            },
            {
                "url": self._form(self.order_service),
                "name": "04_blocaj_fara_linii_eligibile.png",
                "wait": ".o_form_view button[name='action_create_rfq']",
                "click_btn": "button[name='action_create_rfq']",
                "wait_after": ".o_form_view",
                "settle": 4000,
            },
        ]

    def _salesman_shots(self):
        return [
            {
                "url": self._form(self.order),
                "name": "05_oferta_fara_drepturi_achizitii.png",
                "wait": ".o_form_view div[name='order_line']",
                "full": True,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())
        self.capture_screenshots(self._salesman_shots(), login=self.salesman.login)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")
        self.capture_screenshots(self._salesman_shots(), login=self.salesman.login, lang="en_US")
