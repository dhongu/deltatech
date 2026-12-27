# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant (RO) și readme/USAGE.md (EN), plus GIF-ul demo.
#
# Rulare (payment_custom dă transferul bancar, website_sale_stock dă livrarea):
#   ./odoo/odoo-bin -c odoo.conf -d <db> --stop-after-init --test-tags=fise_screenshots \
#       -i deltatech_website_checkout_confirm,payment_custom,website_sale_stock,deltatech_doc_screenshots
import os
import unittest

from odoo import Command
from odoo.tests import HttpCase, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

PREFIX = {"ro_RO": "/ro", "en_US": ""}
PAY_BUTTON = "button[name='o_payment_submit_button']"
HIDE_BACKEND_NAV = "document.querySelectorAll('.o_frontend_to_backend_nav, .fa-bug').forEach(e => e.remove());"
SELECT_JS = (
    HIDE_BACKEND_NAV
    + "const r = document.querySelector('input[name=\"o_payment_radio\"]'); if (r && !r.checked) { r.click(); }"
)
PAY_JS = SELECT_JS + f'setTimeout(() => document.querySelector("{PAY_BUTTON}").click(), 1500);'


@tagged("-at_install", "post_install", "fise_screenshots")
class TestCheckoutConfirmScreenshots(ScreenshotCase or HttpCase):
    screenshots_module = "deltatech_website_checkout_confirm"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        env = cls.env
        modules = env["ir.module.module"].search(
            [("name", "in", ("payment_custom", "website_sale_stock")), ("state", "=", "installed")]
        )
        if len(modules) < 2:
            raise unittest.SkipTest("payment_custom și website_sale_stock trebuie instalate")
        company = cls.prepare_ro_company(name="Magazin Demo SRL")
        ron = env.ref("base.RON")
        ron.active = True
        if not env["account.move.line"].search_count([("company_id", "=", company.id)], limit=1):
            company.currency_id = ron
        env["ir.config_parameter"].set_param("account.use_invoice_terms", False)
        cls.agent = env.ref("base.user_admin")
        cls.agent.write(
            {
                "name": "Andrei Marin",
                "group_ids": [
                    Command.link(env.ref("sales_team.group_sale_manager").id),
                    Command.link(env.ref("stock.group_stock_manager").id),
                ],
            }
        )
        cls.website = env["website"].search([("company_id", "=", company.id)], limit=1)
        # listă de prețuri în RON: pe o bază cu note contabile moneda companiei nu se poate schimba
        env["product.pricelist"].search([]).active = False
        cls.pricelist = env["product.pricelist"].create(
            {"name": "Magazin", "currency_id": ron.id, "website_id": cls.website.id, "selectable": True}
        )
        cls.website.write(
            {
                "name": "Magazin Demo",
                "salesperson_id": cls.agent.id,
                "language_ids": [Command.set((env.ref("base.lang_ro") | env.ref("base.lang_en")).ids)],
                "default_lang_id": env.ref("base.lang_en").id,
            }
        )
        # comenzile demo ale site-ului nu apar în listă
        env["sale.order"].search([("website_id", "!=", False)]).website_id = False
        cls.provider = env.ref("payment.payment_provider_transfer")
        env["payment.provider"].search([("id", "!=", cls.provider.id), ("state", "!=", "disabled")]).state = "disabled"
        cls.provider.write({"company_id": company.id, "state": "enabled", "is_published": True})
        cls.provider.payment_method_ids.active = True
        cls.carrier = env["delivery.carrier"].create(
            {
                "name": "Curier rapid",
                "delivery_type": "fixed",
                "fixed_price": 0.0,
                "is_published": True,
                "product_id": env["product.product"]
                .create({"name": "Transport curier", "type": "service", "taxes_id": [Command.clear()]})
                .id,
            }
        )
        cls.product = env["product.product"].create(
            {
                "name": "Set vase ceramică",
                "type": "consu",
                "list_price": 320.0,
                "is_published": True,
                "taxes_id": [Command.clear()],
            }
        )
        cls.pricelist.item_ids = [
            Command.create(
                {
                    "applied_on": "1_product",
                    "product_tmpl_id": cls.product.product_tmpl_id.id,
                    "compute_price": "fixed",
                    "fixed_price": 320.0,
                }
            )
        ]

    def _address(self, name, email, lang):
        return {
            "name": name,
            "email": email,
            "phone": "+40 722 000 000",
            "street": "Bd. Unirii 12",
            "city": "București",
            "zip": "030167",
            "country_id": self.env.ref("base.ro").id,
            "state_id": self.env.ref("base.RO_B").id,
            "lang": lang,
        }

    def _create_customer(self, name, email, lang):
        partner = self.env["res.partner"].create(self._address(name, email, lang))
        # capture_screenshots se autentifică cu authenticate(login, login): parola = login
        self.env["res.users"].create(
            {
                "name": name,
                "login": email,
                "password": email,
                "lang": lang,
                "partner_id": partner.id,
                "group_ids": [Command.set(self.env.ref("base.group_portal").ids)],
            }
        )
        return partner

    def _create_order(self, partner):
        order = self.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "website_id": self.website.id,
                "pricelist_id": self.pricelist.id,
                "carrier_id": self.carrier.id,
                "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": 1})],
            }
        )
        order._portal_ensure_token()
        return order

    def _revive_path(self, order):
        return f"/shop/cart?id={order.id}&access_token={order.access_token}&revive_method=squash"

    def _capture_flow(self, lang):
        prefix = PREFIX[lang]
        self.agent.lang = lang
        customer = self._create_customer("Ionescu Maria", "maria.ionescu@example.com", lang)
        order = self._create_order(customer)
        providers = self.env.ref("payment.action_payment_provider").id
        menu = self.env.ref("website_sale.menu_ecommerce_payment_providers").id
        self.capture_screenshots(
            [
                {
                    "url": f"action={providers}&menu_id={menu}&id={self.provider.id}&model=payment.provider&view_type=form",
                    "name": "01_transfer_bancar.png",
                    "wait": ".o_form_view",
                    "highlight": [".o_field_widget[name='state']", "button[name='action_toggle_is_published']"],
                    "settle": 2000,
                },
            ],
            viewport=(1500, 900),
            lang=lang,
        )
        # plata reală din magazin: confirmarea vine din pagina de la finalul comenzii
        self.capture_screenshots(
            [
                {"path": self._revive_path(order), "name": "_revive.png", "wait": "body", "trim": False},
                # pasul de adresă reține comanda în sesiune, pentru pagina de confirmare
                {"path": f"{prefix}/shop/checkout", "name": "_checkout.png", "wait": "body", "trim": False},
                {
                    "path": f"{prefix}/shop/payment",
                    "name": "02_plata.png",
                    "wait": PAY_BUTTON,
                    "eval": SELECT_JS,
                    "settle": 3000,
                },
                {
                    "path": f"{prefix}/shop/payment",
                    "name": "03_pagina_confirmare.png",
                    "wait": PAY_BUTTON,
                    "eval": PAY_JS,
                    "settle": 12000,
                },
            ],
            login=customer.email,
            viewport=(1300, 850),
            lang=lang,
        )
        for name in ("_revive.png", "_checkout.png"):
            path = os.path.join(self.screenshots_dir(lang), name)
            if os.path.exists(path):
                os.remove(path)
        order.invalidate_recordset()
        self.assertEqual(order.state, "sale")
        self.assertEqual(order.transaction_ids.state, "pending")

        orders = self.env.ref("website_sale.action_orders_ecommerce").id
        self.capture_screenshots(
            [
                {
                    "url": f"action={orders}&view_type=list",
                    "name": "04_lista_comenzi.png",
                    "wait": ".o_list_view",
                    "settle": 2000,
                },
                {
                    "url": f"action={orders}&id={order.id}&model=sale.order&view_type=form",
                    "name": "05_comanda_de_vanzare.png",
                    "wait": ".o_form_view",
                    "highlight": ["button[name='action_view_delivery']", ".o_statusbar_status"],
                    "settle": 2000,
                },
            ],
            viewport=(1600, 850),
            lang=lang,
        )

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture_flow("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture_flow("en_US")

    def test_capture_gif(self):
        # GIF-ul are o singură sesiune, deci administratorul este și cumpărătorul
        self.agent.partner_id.write(
            {
                "parent_id": False,
                "company_name": False,
                **self._address("Andrei Marin", "andrei.marin@example.com", "en_US"),
            }
        )
        order = self._create_order(self.agent.partner_id)
        orders = self.env.ref("website_sale.action_orders_ecommerce").id
        form = f"action={orders}&id={order.id}&model=sale.order&view_type=form"
        self.capture_gif(
            [
                {"path": self._revive_path(order), "wait": "body", "eval": HIDE_BACKEND_NAV},
                {"path": "/shop/checkout", "wait": "body", "eval": HIDE_BACKEND_NAV},
                {"path": "/shop/payment", "wait": PAY_BUTTON, "eval": SELECT_JS},
                {"caption": "The customer pays by wire transfer", "hold": 2500},
                {"click": PAY_BUTTON, "wait_after": "#order_name"},
                {"eval": HIDE_BACKEND_NAV},
                {"caption": "The confirmation page confirms the order", "hold": 3000},
                {"caption": ""},
                {"goto": form, "wait": ".o_form_view"},
                {"caption": "It is already a sales order, with its delivery", "hold": 3000},
                {"caption": "", "hide_cursor": True, "hold": 600},
            ],
            lang="en_US",
        )
        order.invalidate_recordset()
        self.assertEqual(order.state, "sale")
