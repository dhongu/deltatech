# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Catalogul de vânzare pe categoriile magazinului online" —
# generate în timpul testelor, pe compania „Demo Mobilier SRL": în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează un arbore de categorii de site (Mobilier de birou > Birouri, Scaune; Iluminat > Lămpi;
# Depozitare), produse cu imagini și două oferte (una goală, una cu linii).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_sale_catalog_website,sale_management,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_catalog_website:TestSaleCatalogWebsiteScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

CATALOG_BTN = "button[name='action_add_from_catalog']"
CATALOG_READY = ".o_kanban_view .o_kanban_record"
PANEL_SECTION = ".o_search_panel_section:has(.fa-sitemap)"

# click pe categoria-părinte din arborele de categorii site și așteptarea re-încărcării cardurilor
SELECT_PARENT = """async () => {
    const labels = [...document.querySelectorAll('.o_search_panel_category_value header')];
    const header = labels.find((h) => h.textContent.trim().startsWith('Mobilier de birou'));
    if (header) { header.click(); }
    await new Promise((r) => setTimeout(r, 1500));
}"""

# deschide imaginea mărită a primului produs
OPEN_ZOOM = """async () => {
    const img = document.querySelector('.o_field_image_catalog_zoom img');
    if (img) { img.click(); }
    await new Promise((r) => setTimeout(r, 1500));
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleCatalogWebsiteScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_catalog_website"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Mobilier SRL")
        env = cls.env
        # capturile EN cer limba engleză activă (altfel utilizatorul rămâne în română)
        env["res.lang"]._activate_lang("en_US")
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [Command.link(env.ref("sales_team.group_sale_manager").id)]

        # fără blocul „Terms & Conditions" cu URL-ul serverului de test în subsolul ofertei
        env["ir.config_parameter"].set_param("account.use_invoice_terms", False)

        # catalogul arată doar produsele seedate
        env["product.template"].search([("sale_ok", "=", True)]).write({"sale_ok": False})

        Categ = env["product.public.category"]

        def categ(name, parent=None, seq=10):
            return Categ.create({"name": name, "parent_id": parent.id if parent else False, "sequence": seq})

        office = categ("Mobilier de birou", seq=1)
        desks = categ("Birouri", office, 1)
        chairs = categ("Scaune", office, 2)
        lighting = categ("Iluminat", seq=2)
        lamps = categ("Lămpi", lighting, 1)
        storage = categ("Depozitare", seq=3)
        cls.office = office

        # Prețurile în lei: compania demo rămâne în USD (are deja note contabile), deci prețurile
        # vin dintr-o listă de prețuri RON, cu preț fix pe fiecare produs.
        pricelist = env["product.pricelist"].create(
            {"name": "Listă de prețuri RON", "currency_id": env.ref("base.RON").id, "company_id": company.id}
        )

        def product(name, code, price, image_ref, categs):
            image = env.ref(image_ref).product_tmpl_id.image_1920
            prod = env["product.product"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "list_price": price,
                    "sale_ok": True,
                    "taxes_id": [Command.clear()],
                    "image_1920": image,
                    "public_categ_ids": [Command.set(categs.ids)],
                }
            )
            env["product.pricelist.item"].create(
                {
                    "pricelist_id": pricelist.id,
                    "applied_on": "0_product_variant",
                    "product_id": prod.id,
                    "compute_price": "fixed",
                    "fixed_price": price,
                }
            )
            return prod

        cls.desk = product("Birou reglabil", "BR-160", 1850.0, "product.product_product_4", desks)
        product("Birou de colț", "BC-140", 1420.0, "product.product_product_5", desks)
        cls.chair = product("Scaun ergonomic", "SE-200", 890.0, "product.product_product_12", chairs)
        product("Scaun de conferință", "SC-100", 460.0, "product.product_product_11", chairs)
        product("Organizator de birou", "OB-010", 75.0, "product.desk_organizer", office)
        product("Lampă de birou", "LB-020", 210.0, "product.product_delivery_02", lamps)
        product("Dulap cu uși", "DU-080", 1290.0, "product.product_product_10", storage)
        product("Sertar mobil", "SM-030", 540.0, "product.product_product_27", storage)

        customer = env["res.partner"].create(
            {"name": "Birou Plus SRL", "is_company": True, "city": "Brașov", "property_product_pricelist": pricelist.id}
        )
        order_vals = {"partner_id": customer.id, "company_id": company.id, "pricelist_id": pricelist.id}
        cls.order_empty = env["sale.order"].create(dict(order_vals))
        cls.order_filled = env["sale.order"].create(
            {
                **order_vals,
                "order_line": [
                    Command.create({"product_id": cls.desk.id, "product_uom_qty": 2}),
                    Command.create({"product_id": cls.chair.id, "product_uom_qty": 4}),
                ],
            }
        )

    def _shots(self):
        empty = f"id={self.order_empty.id}&model=sale.order&view_type=form"
        filled = f"id={self.order_filled.id}&model=sale.order&view_type=form"
        catalog = {"click_btn": CATALOG_BTN, "wait_after": CATALOG_READY, "settle": 2000}
        return [
            {
                "url": empty,
                "name": "01_comanda_buton_catalog.png",
                "wait": ".o_form_view",
                "highlight": CATALOG_BTN,
            },
            {
                "url": empty,
                "name": "02_catalog_categorii_site.png",
                "wait": ".o_form_view",
                **catalog,
                "highlight": PANEL_SECTION,
            },
            {
                "url": empty,
                "name": "03_catalog_categorie_parinte.png",
                "wait": ".o_form_view",
                **catalog,
                "eval": SELECT_PARENT,
                "highlight": ".o_search_panel_category_value header.active",
            },
            {
                "url": empty,
                "name": "04_catalog_imagine_marita.png",
                "wait": ".o_form_view",
                **catalog,
                "eval": OPEN_ZOOM,
            },
            {
                "url": filled,
                "name": "05_catalog_cantitati.png",
                "wait": ".o_form_view",
                **catalog,
                "highlight": [".o_kanban_record.o_product_added", ".o-kanban-button-back"],
            },
            {
                "url": filled,
                "name": "06_comanda_linii.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='order_line'] tr.o_data_row td[name='product_uom_qty']",
                    "div[name='order_line'] tr.o_data_row td[name='price_subtotal']",
                ],
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        action = self.env.ref("sale.action_quotations_with_onboarding")
        menu = self.env.ref("sale.sale_menu_root")
        parent = ".o_search_panel_category_value header:has-text('Mobilier de birou')"
        return [
            {
                "goto": f"action={action.id}&menu_id={menu.id}&id={self.order_empty.id}"
                "&model=sale.order&view_type=form",
                "wait": ".o_form_view",
            },
            {
                "caption": {
                    "ro_RO": "Oferta se completează din catalog",
                    "en_US": "The quotation is filled from the catalog",
                }
            },
            {"click": CATALOG_BTN, "wait_after": CATALOG_READY, "hold": 1200},
            {
                "caption": {
                    "ro_RO": "În stânga, categoriile magazinului online",
                    "en_US": "On the left, the online shop categories",
                }
            },
            {"move": PANEL_SECTION, "hold": 1200},
            {
                "caption": {
                    "ro_RO": "Categoria-părinte include și subcategoriile",
                    "en_US": "A parent category includes its subcategories",
                }
            },
            {"click": parent, "hold": 2000},
            {"caption": {"ro_RO": "Un click pe imagine o mărește", "en_US": "A click on the image enlarges it"}},
            {"click": ".o_field_image_catalog_zoom img", "wait_after": ".modal img", "hold": 2200},
            {"click": ".modal .btn-close", "hold": 600},
            {"caption": {"ro_RO": "Un click pe card adaugă produsul", "en_US": "A click on the card adds the product"}},
            {
                "click": ".o_kanban_record:first-child .o_product_catalog_buttons button, .o_kanban_record:first-child",
                "hold": 1500,
            },
            {"click": ".o-kanban-button-back", "wait_after": ".o_form_view", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
