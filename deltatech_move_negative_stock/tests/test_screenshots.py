# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Acoperirea stocului negativ" — generate în timpul testelor,
# pe compania „Demo Retail SRL" în RON: în RO pentru fișă și în EN (static/description/en/)
# pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează locația internă „Showroom" (cu responsabil), trei produse vândute din showroom peste
# stoc (cantități negative acolo, stoc pozitiv în depozit) și un transfer intern în ciornă,
# din stocul depozitului către showroom.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_move_negative_stock,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_move_negative_stock:TestNegativeStockScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest
from html import escape

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

EMAIL_HTML = """<html><head><meta charset="utf-8"><style>
body {{font-family: -apple-system, 'Segoe UI', Roboto, Arial, sans-serif; background: #f2f2f2; margin: 0;
       padding: 24px;}}
.mail {{width: 760px; background: #fff; border: 1px solid #ddd; border-radius: 6px; padding: 20px 24px;}}
.meta {{color: #555; font-size: 13px; border-bottom: 1px solid #eee; padding-bottom: 10px; margin-bottom: 14px;}}
.meta b {{color: #222;}}
.subject {{font-size: 18px; font-weight: 600; color: #222; margin-bottom: 6px;}}
.body {{font-size: 14px; color: #222; line-height: 1.6;}}
</style></head><body><div class="mail">
<div class="subject">{subject}</div>
<div class="meta">{to_label}: <b>{to}</b></div>
<div class="body">{body}</div>
</div></body></html>"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestNegativeStockScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_move_negative_stock"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Retail SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [
            Command.link(env.ref("stock.group_stock_manager").id),
            Command.link(env.ref("stock.group_stock_multi_locations").id),
        ]
        cls.manager = env["res.users"].create(
            {
                "name": "Ioana Popescu",
                "login": "ioana.popescu@demo-retail.ro",
                "email": "ioana.popescu@demo-retail.ro",
                "company_id": company.id,
                "company_ids": [Command.link(company.id)],
                "group_ids": [Command.link(env.ref("stock.group_stock_user").id)],
                "lang": "ro_RO",
            }
        )

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        stock = warehouse.lot_stock_id
        cls.showroom = env["stock.location"].create(
            {
                "name": "Showroom",
                "usage": "internal",
                "location_id": warehouse.view_location_id.id,
                "company_id": company.id,
                "user_id": cls.manager.id,
            }
        )
        int_type = warehouse.int_type_id
        # tipul de operație creat în română nu are numele în engleză: îl dăm pentru capturile EN
        int_type.with_context(lang="en_US").name = "Internal Transfers"
        int_type.with_context(lang="ro_RO").name = "Transferuri interne"

        def product(name, code, in_stock, showroom_qty):
            prod = env["product.product"].create(
                {"name": name, "default_code": code, "type": "consu", "is_storable": True}
            )
            env["stock.quant"]._update_available_quantity(prod, stock, in_stock)
            env["stock.quant"]._update_available_quantity(prod, cls.showroom, showroom_qty)
            return prod

        # vândute din showroom peste ce era acolo: stoc negativ în showroom, marfă în depozit
        product("Lampă de birou LED", "LB-10", 40, -3)
        product("Scaun ergonomic Flex", "SE-20", 25, -2)
        product("Covor modular 50x50", "CM-50", 120, -12)
        # stoc pozitiv în showroom: nu apare în transfer
        product("Raft metalic 5 polițe", "RM-05", 10, 4)

        # tip de operație dedicat, cu locațiile implicite (captura EN din CONFIGURE.md)
        cls.refill_type = env["stock.picking.type"].create(
            {
                "name": "Spre showroom",
                "code": "internal",
                "sequence_code": "SHR",
                "warehouse_id": warehouse.id,
                "company_id": company.id,
                "default_location_src_id": stock.id,
                "default_location_dest_id": cls.showroom.id,
            }
        )
        cls.refill_type.with_context(lang="en_US").name = "To Showroom"

        cls.picking = (
            env["stock.picking"]
            .with_context(mail_create_nolog=True)
            .create(
                {
                    "picking_type_id": int_type.id,
                    "location_id": stock.id,
                    "location_dest_id": cls.showroom.id,
                }
            )
        )
        env.flush_all()

    def _email_html(self, lang):
        template = self.env.ref("deltatech_move_negative_stock.mail_template_negative_stock").with_context(lang=lang)
        location = self.showroom.with_context(lang=lang)
        # produsele și unitatea de măsură din corp se scriu în limba responsabilului
        self.manager.lang = lang
        subject = template._render_field("subject", location.ids)[location.id]
        body = template._render_field("body_html", location.ids)[location.id]
        return EMAIL_HTML.format(
            subject=escape(subject),
            to_label="Către" if lang == "ro_RO" else "To",
            to=escape(f"{self.manager.name} <{self.manager.email}>"),
            body=body,
        )

    def _url(self, record, action_xmlid, menu_xmlid, view_type="form"):
        action = self.env.ref(action_xmlid)
        menu = self.env.ref(menu_xmlid)
        url = f"action={action.id}&menu_id={menu.id}"
        if action._name == "ir.actions.server":
            # acțiunea de server își alege singură modelul și vederea
            return url
        url += f"&model={record._name}&view_type={view_type}"
        if view_type == "form":
            url += f"&id={record.id}"
        return url

    def _picking_url(self):
        return self._url(self.picking, "stock.action_picking_tree_internal", "stock.int_picking")

    def _shots(self):
        quants = self.env["stock.quant"]
        return [
            {
                "url": self._url(self.showroom, "stock.action_location_form", "stock.menu_action_location_form"),
                "name": "01_locatie_responsabil.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "highlight": ["div[name='user_id']"],
            },
            {
                "url": self._url(
                    quants, "stock.action_view_inventory_tree", "stock.menu_action_inventory_tree", view_type="list"
                ),
                "name": "02_stoc_negativ.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": ["th[data-name='quantity']"],
            },
            {
                "url": self._picking_url(),
                "name": "03_transfer_ciorna.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='location_id']",
                    "div[name='location_dest_id']",
                    "button[name='get_negative_products']",
                ],
            },
            {
                "url": self._picking_url(),
                "name": "04_linii_adaugate.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='get_negative_products']",
                "wait_after": "div[name='move_ids'] .o_data_row",
                "settle": 2500,
                "highlight": ["div[name='move_ids'] td[name='product_uom_qty']"],
            },
            {
                "html": {"ro_RO": self._email_html("ro_RO"), "en_US": self._email_html("en_US")},
                "name": "05_email_stoc_negativ.png",
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def test_capture_configure(self):  # EN -> static/description/en/, pentru readme/CONFIGURE.md
        shot = {
            "url": self._url(self.refill_type, "stock.action_picking_type_list", "stock.menu_pickingtype"),
            "name": "00_tip_operatie_reaprovizionare.png",
            "wait": ".o_form_view",
            "timeout": 60000,
            "highlight": ["div[name='default_location_src_id_div']", "div[name='default_location_dest_id_div']"],
        }
        self.capture_screenshots([shot], hide_systray=True, lang="en_US")

    def _gif_steps(self):
        quants = self.env["stock.quant"]
        return [
            {
                "goto": self._url(
                    quants, "stock.action_view_inventory_tree", "stock.menu_action_inventory_tree", view_type="list"
                ),
                "wait": ".o_list_view .o_data_row",
                "timeout": 60000,
            },
            {
                "caption": "The showroom sold more than it held",
                "move": "tr.o_data_row:has(td:has-text('Showroom')) td[name='quantity']",
                "hold": 2500,
            },
            {"goto": self._picking_url(), "wait": ".o_form_view"},
            {"caption": "A draft transfer from the warehouse to the showroom", "move": "div[name='location_dest_id']"},
            {"hold": 1200},
            {"caption": "One click fetches the negative products", "move": "button[name='get_negative_products']"},
            {
                "click": "button[name='get_negative_products']",
                "wait_after": "div[name='move_ids'] .o_data_row",
                "hold": 800,
            },
            {
                "caption": "Each quantity brings the showroom back to zero",
                "move": "div[name='move_ids'] th[data-name='product_uom_qty']",
                "hold": 3000,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
