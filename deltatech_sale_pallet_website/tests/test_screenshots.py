# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Vânzarea pe paleți în magazinul online" — generate în timpul
# testelor, în limba RO (fișa) și EN (readme/USAGE.md), plus GIF-ul demo pentru Apps (EN).
#
# Fluxul: paletizarea pe produs (produsul palet și cantitatea minimă), prețul pe palet afișat pe
# pagina produsului din magazin, liniile de palet adăugate automat în coș.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_sale_pallet_website,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_pallet_website:TestPalletWebsiteScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# subsolul site-ului nu ține de flux și lungește captura
HIDE_FOOTER_JS = "document.querySelectorAll('footer, #footer, .o_footer_copyright').forEach((e) => e.remove())"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPalletWebsiteScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_pallet_website"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        # în 20.0 get_current_website() nu mai există; site-ul implicit e în base
        cls.website = cls.env.ref("base.default_website")
        lang_ro = cls.env.ref("base.lang_ro")
        lang_en = cls.env.ref("base.lang_en")
        # magazinul în română, cu engleza ca a doua limbă (capturile EN pentru USAGE.md)
        cls.website.write(
            {
                "name": "Magazin Demo Construcții",
                "language_ids": [Command.set((lang_ro | lang_en).ids)],
                "default_lang_id": lang_ro.id,
            }
        )
        country_ro = cls.env.ref("base.ro")
        state_b = cls.env["res.country.state"].search([("country_id", "=", country_ro.id), ("code", "=", "B")], limit=1)
        cls.admin_partner = cls.env.ref("base.user_admin").partner_id
        cls.admin_partner.write(
            {
                "street": "Bd. Unirii nr. 1",
                "city": "București",
                "zip": "030167",
                "country_id": country_ro.id,
                "state_id": state_b.id,
                "email": "admin@example.ro",
            }
        )
        # paletul: un produs vândut la prețul lui
        cls.pallet = cls._create_product("Palet EURO", "EURO pallet", "PAL-EURO", 45.0, published=False)
        # cărămida: 100 de bucăți umplu un palet
        cls.bricks = cls._create_product(
            "Cărămidă plină 240x115x63",
            "Solid brick 240x115x63",
            "CAR-240",
            2.5,
            pallet_product_id=cls.pallet.id,
            pallet_qty_min=100,
        )

    @classmethod
    def _create_product(cls, name_ro, name_en, code, price, published=True, **extra):
        template = cls.env["product.template"].create(
            {
                "name": name_ro,
                "default_code": code,
                "type": "consu",
                "is_storable": True,
                "list_price": price,
                "sale_ok": True,
                "is_published": published,
                "website_id": cls.website.id,
                # fără taxe: prețurile din magazin și din coș sunt chiar prețurile de vânzare
                "taxes_id": [Command.clear()],
                **extra,
            }
        )
        template.update_field_translations("name", {"ro_RO": name_ro, "en_US": name_en})
        return template.product_variant_id

    def _seed_cart(self):
        """Coșul clientului: 250 de cărămizi, deci 2 paleți plini (al treilea, incomplet, nu se pune)."""
        cart = self.env["sale.order"].create({"partner_id": self.admin_partner.id, "website_id": self.website.id})
        cart._cart_add(product_id=self.bricks.id, quantity=250)
        return cart

    def _shots(self):
        product_form = f"id={self.bricks.product_tmpl_id.id}&model=product.template&view_type=form"
        product_url = self.bricks.website_url
        return [
            # 1. paletizarea pe produs: produsul palet, cantitatea pe palet și prețul pe palet
            {
                "url": product_form,
                "name": "01_produs_paletizare.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Inventar", "en_US": "Inventory"},
                "highlight": [
                    "div[name='pallet_product_id']",
                    "div[name='pallet_qty_min']",
                    "div[name='pallet_price']",
                ],
            },
            # 2. pagina produsului din magazin: prețul la cumpărarea unui palet întreg
            {
                "path": {"ro_RO": product_url, "en_US": f"/en{product_url}"},
                "name": "02_magazin_pret_palet.png",
                "wait": "#product_detail",
                "settle": 2500,
                "eval": HIDE_FOOTER_JS,
                "highlight": ["#product_details p.text-muted:has(span)"],
            },
            # 3. coșul: linia de palet adăugată automat, cu numărul de paleți plini
            {
                "path": {"ro_RO": "/shop/cart", "en_US": "/en/shop/cart"},
                "name": "03_cos_linie_palet.png",
                "wait": "#cart_products",
                "settle": 2500,
                "eval": HIDE_FOOTER_JS,
                "highlight": {
                    "ro_RO": [
                        "#cart_products .o_cart_product:has-text('Cărămidă')",
                        "#cart_products .o_cart_product:has-text('Palet EURO')",
                    ],
                    "en_US": [
                        "#cart_products .o_cart_product:has-text('Solid brick')",
                        "#cart_products .o_cart_product:has-text('EURO pallet')",
                    ],
                },
            },
        ]

    def test_capture_fise(self):
        self._seed_cart()
        self.capture_screenshots(self._shots(), viewport=(1920, 1100), hide_systray=True)

    def test_capture_usage(self):
        self._seed_cart()
        self.capture_screenshots(self._shots(), viewport=(1920, 1100), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        product_url = self.bricks.website_url
        pallet_info = "#product_details p.text-muted:has(span)"
        return [
            {"path": f"/en{product_url}", "wait": "#product_detail"},
            {"caption": "Bricks are sold by the pallet", "move": pallet_info, "hold": 1500},
            {
                "caption": "The customer orders 250 bricks",
                "type": "250",
                "into": "input[name='add_qty']",
                "clear": True,
            },
            {"click": "#add_to_cart", "wait_after": ".my_cart_quantity:text-is('252')", "timeout": 30000, "hold": 1500},
            {"path": "/en/shop/cart", "wait": "#cart_products"},
            {
                "caption": "Two full pallets are added to the cart",
                "move": "#cart_products .o_cart_product:has-text('EURO pallet')",
            },
            {"hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
