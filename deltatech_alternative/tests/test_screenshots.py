# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Coduri alternative de produs" — generate în timpul
# testelor, pe compania „Demo Piese Auto SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează trei piese auto stocabile, cu coduri alternative (OEM, producători, un cod
# vechi ascuns), o cerere de ofertă în ciornă (pentru lista de alegere a produsului), o
# comandă de achiziție confirmată (cu recepția ei) și o comandă de vânzare confirmată.
# Codurile celei de-a treia piese sunt introduse pe un singur rând și separate de
# acțiunea planificată, apelată din seed.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_alternative,sale_management,purchase,deltatech_doc_screenshots \
#       --test-tags=/deltatech_alternative:TestAlternativeScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Afișează o coloană opțională (ascunsă implicit) în primul tabel x2many al formularului:
# deschide meniul coloanelor opționale, bifează câmpul și închide meniul.
SHOW_OPTIONAL_COLUMN = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const toggle = document.querySelector('.o_field_x2many .o_optional_columns_dropdown_toggle');
    toggle.closest('button, .dropdown-toggle, .o-dropdown').click();
    await sleep(600);
    const box = document.querySelector(".o-dropdown--menu input[name='alternative_code']");
    if (box && !box.checked) {
        box.click();
        await sleep(600);
    }
    // Odoo 20: un click pe foaie nu mai închide meniul; se închide din același buton
    if (document.querySelector(".o-dropdown--menu input[name='alternative_code']")) {
        toggle.closest('button, .dropdown-toggle, .o-dropdown').click();
        await sleep(600);
    }
    // coloana afișată, colorată ca să se vadă în captură
    const style = document.createElement('style');
    style.textContent = "th[data-name='alternative_code'], td[name='alternative_code']"
        + " {background: #fde7cf !important; font-weight: 600;}";
    document.head.appendChild(style);
}"""

# Adaugă o linie nouă pe cererea de ofertă și tastează un cod alternativ în câmpul
# produsului, ca să se deschidă lista de alegere.
TYPE_ALT_CODE_ON_LINE = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector("div[name='order_line'] .o_field_x2many_list_row_add button").click();
    await sleep(1200);
    const input = document.querySelector("div[name='order_line'] .o_selected_row div[name='product_id'] input");
    input.focus();
    input.value = 'OC 90';
    input.dispatchEvent(new Event('input', {bubbles: true}));
    await sleep(1800);
}"""

# Tastează un cod alternativ în bara de căutare a listei de produse.
TYPE_ALT_CODE_IN_SEARCH = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const input = document.querySelector('.o_searchview_input');
    input.focus();
    input.value = 'W 712';
    input.dispatchEvent(new Event('input', {bubbles: true}));
    await sleep(1200);
    // opțiunea de căutare în codurile alternative, marcată ca în celelalte capturi
    const items = [...document.querySelectorAll('.o_searchview_autocomplete .o-dropdown-item, .o_searchview_autocomplete li')];
    const item = items.find((el) => el.textContent.includes('Alternative'));
    if (item) {
        item.style.outline = '2px solid #f0802b';
        item.style.background = '#fde7cf';
    }
}"""

SCROLL_TO_SETTINGS = """async () => {
    document.querySelector('#alternative_search').scrollIntoView({block: 'center'});
    await new Promise((r) => setTimeout(r, 800));
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestAlternativeScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_alternative"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Piese Auto SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        groups = [
            "sales_team.group_sale_manager",
            "purchase.group_purchase_manager",
            "stock.group_stock_manager",
        ]
        admin.group_ids = [Command.link(env.ref(xmlid).id) for xmlid in groups]

        set_bool = env["ir.config_parameter"].sudo().set_bool
        set_bool("alternative.search_name", True)
        set_bool("alternative.dropdown_code_first", True)
        set_bool("alternative.dropdown_show_qty", True)

        env["product.pricelist"].search([("company_id", "in", [company.id, False])]).write(
            {"name": "Listă standard", "currency_id": company.currency_id.id}
        )
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"

        def product(name, code, price, cost, codes, used_for=False):
            return env["product.product"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "is_storable": True,
                    # fără taxe: baza de test nu are planul RO, iar taxa generică de 15% ar deruta
                    "taxes_id": [Command.clear()],
                    "supplier_taxes_id": [Command.clear()],
                    "list_price": price,
                    "standard_price": cost,
                    "used_for": used_for,
                    "alternative_ids": [
                        Command.create({"name": alt, "sequence": seq, "hide": hide})
                        for seq, (alt, hide) in enumerate(codes, start=1)
                    ],
                }
            )

        cls.oil_filter = product(
            "Filtru ulei motor",
            "FU-1001",
            45.0,
            28.0,
            [("W 712/75", False), ("OC 90", False), ("0 451 103 316", False), ("FU-VECHI-12", True)],
            used_for="Dacia Logan 1.5 dCi, Renault Clio III 1.5 dCi",
        )
        cls.air_filter = product(
            "Filtru aer motor",
            "FA-2002",
            60.0,
            36.0,
            [("C 2774/2", False), ("LX 1566", False)],
            used_for="Dacia Duster 1.5 dCi",
        )
        # codurile introduse pe un singur rând, separate apoi de acțiunea planificată
        cls.brake_pads = product(
            "Plăcuțe frână față",
            "PF-3003",
            180.0,
            110.0,
            [("GDB1330; 0 986 424 795, 8DB 355 019-311", False)],
            used_for="Dacia Logan, Dacia Sandero",
        )
        env["product.alternative"].split_multi_codes()

        stock = warehouse.lot_stock_id
        for prod, qty in ((cls.oil_filter, 24), (cls.air_filter, 10), (cls.brake_pads, 6)):
            env["stock.quant"]._update_available_quantity(prod, stock, qty)

        cls.vendor = env["res.partner"].create({"name": "Auto Distribuție SRL", "city": "Pitești", "lang": "ro_RO"})
        cls.customer = env["res.partner"].create({"name": "Service Auto Rapid SRL", "city": "Brașov", "lang": "ro_RO"})

        # cererea de ofertă în ciornă: aici se tastează codul alternativ (pasul 5)
        cls.rfq = env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "order_line": [Command.create({"product_id": cls.air_filter.id, "product_qty": 5})],
            }
        )
        # comanda confirmată, cu recepția ei (pasul 7)
        cls.purchase = env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "order_line": [
                    Command.create({"product_id": cls.oil_filter.id, "product_qty": 12}),
                    Command.create({"product_id": cls.brake_pads.id, "product_qty": 4}),
                ],
            }
        )
        cls.purchase.button_confirm()
        cls.receipt = cls.purchase.picking_ids[:1]

        cls.order = env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
                "order_line": [
                    Command.create({"product_id": cls.oil_filter.id, "product_uom_qty": 2}),
                    Command.create({"product_id": cls.brake_pads.id, "product_uom_qty": 1}),
                ],
            }
        )
        cls.order.action_confirm()
        cls.cron = env.ref("deltatech_alternative.ir_cron_split_alternative_codes")
        env.flush_all()

    def _url(self, action_xmlid, menu_xmlid, model, res_id=None, view_type="form"):
        action = self.env.ref(action_xmlid)
        menu = self.env.ref(menu_xmlid)
        url = f"action={action.id}&menu_id={menu.id}&model={model}&view_type={view_type}"
        return f"{url}&id={res_id}" if res_id else url

    def _product_url(self, product=None, view_type="form"):
        return self._url(
            "stock.product_template_action_product",
            "stock.menu_product_variant_config_stock",
            "product.template",
            product.product_tmpl_id.id if product else None,
            view_type,
        )

    def _rfq_url(self, order):
        return self._url("purchase.purchase_rfq", "purchase.menu_purchase_rfq", "purchase.order", order.id)

    def _shots(self):
        return [
            {
                "url": self._url(
                    "stock.action_stock_config_settings",
                    "stock.menu_stock_general_settings",
                    "res.config.settings",
                ),
                "name": "01_setari_cautare_alternativa.png",
                "wait": "#alternative_search",
                "timeout": 60000,
                "eval": SCROLL_TO_SETTINGS,
                "highlight": [
                    "#alternative_search",
                    "#alternative_dropdown_code_first",
                    "#alternative_dropdown_show_qty",
                ],
            },
            {
                "url": self._product_url(self.oil_filter),
                "name": "02_produs_tab_alternative.png",
                "wait": ".o_form_view",
                "click_tab": "Alternative",
                "highlight": [".o_notebook .nav-link.active"],
            },
            {
                "url": self._product_url(self.oil_filter),
                "name": "03_produs_cod_alternativ.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='alternative_code']", "div[name='used_for']"],
            },
            {
                "url": self._product_url(view_type="list"),
                "name": "04_lista_produse_cautare_cod.png",
                "wait": ".o_list_view",
                "eval": TYPE_ALT_CODE_IN_SEARCH,
            },
            {
                "url": self._rfq_url(self.rfq),
                "name": "05_comanda_achizitie_cautare_cod.png",
                "wait": ".o_form_view",
                "eval": TYPE_ALT_CODE_ON_LINE,
                "eval_wait": 1500,
                "highlight": [".o-autocomplete--dropdown-menu"],
                "settle": 800,
            },
            {
                "url": self._url("sale.action_orders", "sale.menu_sale_order", "sale.order", self.order.id),
                "name": "06_comanda_vanzare_coloana_cod.png",
                "wait": ".o_form_view",
                "eval": SHOW_OPTIONAL_COLUMN,
            },
            {
                "url": self._url(
                    "stock.action_picking_tree_incoming", "stock.in_picking", "stock.picking", self.receipt.id
                ),
                "name": "07_receptie_coloana_cod.png",
                "wait": ".o_form_view",
                "eval": SHOW_OPTIONAL_COLUMN,
            },
            {
                "path": f"/odoo/action-base.ir_cron_act/{self.cron.id}?debug=1",
                "name": "08_actiune_planificata_separare.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='active'] .form-switch", "button[name='method_direct_trigger']"],
            },
            {
                "url": self._product_url(self.brake_pads),
                "name": "09_produs_coduri_separate.png",
                "wait": ".o_form_view",
                "click_tab": "Alternative",
                "highlight": [".o_notebook .nav-link.active"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        line = "div[name='order_line']"
        return [
            {"goto": self._product_url(self.oil_filter), "wait": ".o_form_view"},
            {"caption": "One part, known under many codes", "hold": 1500},
            {"click": ".o_notebook .nav-link:has-text('Alternative')", "wait_after": "div[name='alternative_ids']"},
            {
                "caption": "Every vendor and OEM code is listed here",
                "move": "div[name='alternative_ids']",
                "hold": 2200,
            },
            {"goto": self._rfq_url(self.rfq), "wait": ".o_form_view"},
            {"caption": "On an order, type any of those codes"},
            {"click": f"{line} .o_field_x2many_list_row_add button", "wait_after": f"{line} .o_selected_row"},
            {"type": "OC 90", "into": f"{line} .o_selected_row div[name='product_id'] input"},
            {"caption": "The part is found, with its code and stock", "wait": ".o-autocomplete--dropdown-menu"},
            {"move": ".o-autocomplete--dropdown-item:first-child", "hold": 2500},
            {"click": ".o-autocomplete--dropdown-item:first-child", "hold": 1500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
