# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Reguli de reaprovizionare create automat" — generate în timpul
# testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seed: două depozite cu „Generate Reorder Rules", ruta Buy marcată pentru regulile automate,
# un produs stocabil nou (primește regula automat în ambele depozite), un produs nestocat (fără
# regulă) și două produse existente fără regulă (create cu parametrul care oprește crearea
# automată), pentru acțiunea „Create rule" și pentru asistent.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_auto_reorder_rule,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_auto_reorder_rule:TestAutoReorderRuleScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import json
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

PARAM = "deltatech_auto_reorder_rule.dont_auto_create_rule"

# Bifează rândurile din listă (după numele produselor) și deschide meniul Acțiune.
SELECT_AND_OPEN_ACTIONS = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const names = %s;
    for (let i = 0; i < 40 && document.querySelectorAll('.o_data_row').length < 4; i++) {
        await sleep(250);
    }
    await sleep(500);
    for (const row of document.querySelectorAll('.o_data_row')) {
        if (names.some((n) => row.textContent.includes(n))) {
            row.querySelector('td.o_list_record_selector').click();
            await sleep(400);
        }
    }
    for (let i = 0; i < 20 && !document.querySelector('.o_cp_action_menus [data-hotkey="u"]'); i++) {
        await sleep(250);
    }
    document.querySelector('.o_cp_action_menus [data-hotkey="u"]').click();
    await sleep(900);
}"""

# Deschide o acțiune (dialog) peste ecranul curent.
DO_ACTION = """async () => {
    await odoo.__WOWL_DEBUG__.root.env.services.action.doAction(%s);
    await new Promise((r) => setTimeout(r, 2000));
}"""

# Afișează coloanele opționale cerute (Declanșator, Rută) din meniul ⚙ al listei.
SHOW_COLUMNS = """
    for (let i = 0; i < 40 && !document.querySelector('.o_data_row'); i++) {
        await sleep(250);
    }
    await sleep(800);
    for (const name of %s) {
        if (document.querySelector(`.o_list_table th[data-name='${name}']`)) continue;
        if (!document.querySelector('.o_optional_columns_dropdown')) {
            document.querySelector('.o_optional_columns button').click();
            await sleep(600);
        }
        const box = document.querySelector(`.o_optional_columns_dropdown input[name='${name}']`);
        if (box) {
            box.click();
            await sleep(700);
        }
    }
    document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
    await sleep(400);
    if (document.querySelector('.o_optional_columns_dropdown')) {
        document.querySelector('.o_optional_columns button').click();
    }
    await sleep(800);
"""

# Scoate filtrele implicite din căutare („De reaprovizionat”), ca să se vadă și regulile cu
# min/max 0, apoi afișează coloanele Declanșator și Rută.
CLEAR_FILTERS = (
    """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let i = 0; i < 10; i++) {
        const remove = document.querySelector('.o_searchview_facet .o_facet_remove');
        if (!remove) break;
        remove.click();
        await sleep(700);
    }
    await sleep(800);"""
    + SHOW_COLUMNS % '["trigger", "route_id"]'
    + "}"
)

SHOW_ROUTE = (
    "async () => {\n    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));"
    + SHOW_COLUMNS % '["trigger", "route_id"]'
    + "}"
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestAutoReorderRuleScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_auto_reorder_rule"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in (
            "stock.group_stock_manager",
            "stock.group_stock_multi_warehouses",
            "stock.group_stock_multi_locations",
            "stock.group_adv_location",
        ):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]

        cls.wh_main = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.wh_main.write({"name": "Depozit central", "code": "WH"})
        cls.wh_west = env["stock.warehouse"].create(
            {"name": "Depozit Cluj", "code": "CJ", "company_id": company.id, "generate_reorder_rules": True}
        )
        cls.shelf = env["stock.location"].create(
            {"name": "Raft A", "location_id": cls.wh_main.lot_stock_id.id, "usage": "internal"}
        )

        # fără taxele implicite ale companiei de test (15%), care nu sunt cote RO
        company.write({"account_sale_tax_id": False, "account_purchase_tax_id": False})
        # Produsele și regulile se creează ca administratorul (ca un utilizator real). Ca OdooBot
        # (superuser), regulile manuale fără cantitate de comandat sunt șterse de Odoo la
        # deschiderea ecranului Reaprovizionare.
        cls.admin_env = env(user=admin)

        cls.route = env.ref("purchase_stock.route_warehouse0_buy")
        env["stock.route"].search([("use_this_for_auto_rules", "=", True)]).use_this_for_auto_rules = False
        cls.route.use_this_for_auto_rules = True

        # produse existente, create înainte de activarea modulului: fără regulă
        env["ir.config_parameter"].sudo().set_param(PARAM, "True")
        cls.old_paint, cls.old_roller = cls.admin_env["product.template"].create(
            [
                {"name": "Vopsea lavabilă albă 15 L", "default_code": "VL-15", "type": "consu", "is_storable": True},
                {"name": "Trafalet 25 cm", "default_code": "TR-25", "type": "consu", "is_storable": True},
            ]
        )
        env["ir.config_parameter"].sudo().set_param(PARAM, "False")

        # produs nou, stocabil: primește regula automat în ambele depozite
        cls.new_product = cls.admin_env["product.template"].create(
            {"name": "Bandă de mascare 48 mm", "default_code": "BM-48", "type": "consu", "is_storable": True}
        )
        # produs nestocat: fără regulă
        cls.service_like = cls.admin_env["product.template"].create(
            {"name": "Folie de protecție (consumabil)", "default_code": "FP-01", "type": "consu"}
        )
        env.flush_all()

        cls.act_products = env.ref("stock.product_template_action_product").id
        cls.menu_products = env.ref("stock.menu_product_variant_config_stock").id
        cls.menu_replenish = env.ref("stock.menu_reordering_rules_replenish").id

    # ------------------------------------------------------------------
    def _product_url(self, template):
        return (
            f"action={self.act_products}&menu_id={self.menu_products}"
            f"&model=product.template&view_type=form&id={template.id}"
        )

    def _wizard_action(self):
        return {
            "type": "ir.actions.act_window",
            "name": {"ro_RO": "Detalii reguli reaprovizionare", "en_US": "Order Rules Details"},
            "res_model": "order.rules.details.wizard",
            "views": [[False, "form"]],
            "target": "new",
            "context": {
                "active_id": self.old_paint.id,
                "active_model": "product.template",
                "default_min_quantity": 20,
                "default_max_quantity": 60,
                "default_trigger": "manual",
                "default_stock_location_ids": [[6, 0, [self.shelf.id]]],
            },
        }

    def _do_action(self, lang):
        action = self._wizard_action()
        action["name"] = action["name"][lang]
        return DO_ACTION % json.dumps(action)

    def _shots_before(self):
        """Configurarea, pasul 1, pasul 2 și asistentul (înainte de a crea regulile)."""
        names = json.dumps([self.old_paint.name, self.old_roller.name])
        return [
            {
                "url": f"action={self.env.ref('stock.action_warehouse_form').id}"
                f"&model=stock.warehouse&view_type=form&id={self.wh_main.id}",
                "name": "01_depozit_generare_reguli.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "highlight": ["div[name='generate_reorder_rules']"],
            },
            {
                "url": f"action={self.env.ref('stock.action_routes_form').id}"
                f"&model=stock.route&view_type=form&id={self.route.id}",
                "name": "02_ruta_reguli_automate.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='use_this_for_auto_rules']"],
            },
            {
                "url": self._product_url(self.new_product),
                "name": "03_produs_nou_stocabil.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='is_storable']", "button[name='action_view_orderpoints']"],
            },
            {
                "url": self._product_url(self.new_product),
                "name": "04_reguli_produs_nou.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_view_orderpoints']",
                "wait_after": ".o_list_view",
                "settle": 2000,
                "eval": SHOW_ROUTE,
                "highlight": [
                    "th[data-name='location_id']",
                    "th[data-name='trigger']",
                    "th[data-name='product_min_qty']",
                    "th[data-name='product_max_qty']",
                    "th[data-name='route_id']",
                ],
            },
            {
                "url": f"action={self.act_products}&menu_id={self.menu_products}&model=product.template&view_type=list",
                "name": "05_lista_produse_creeaza_regula.png",
                "wait": ".o_list_view",
                "eval": SELECT_AND_OPEN_ACTIONS % names,
                "highlight": {
                    "ro_RO": ".o-dropdown--menu .o-dropdown-item:has-text('Creează regulă')",
                    "en_US": ".o-dropdown--menu .o-dropdown-item:has-text('Create rule')",
                },
            },
            {
                "url": self._product_url(self.old_paint),
                "name": "06_asistent_reguli.png",
                "wait": ".o_form_view",
                "eval": {"ro_RO": self._do_action("ro_RO"), "en_US": self._do_action("en_US")},
                "highlight": [
                    ".modal div[name='min_quantity']",
                    ".modal div[name='max_quantity']",
                    ".modal div[name='stock_location_ids']",
                    ".modal button[name='do_create']",
                ],
            },
        ]

    def _apply_actions(self):
        """Ce face operatorul în pașii 2 și 3: Create rule pe produsele existente, apoi asistentul."""
        (self.old_paint | self.old_roller).with_env(self.admin_env).product_variant_ids.create_rule()
        wizard = self.admin_env["order.rules.details.wizard"].create(
            {
                "min_quantity": 20,
                "max_quantity": 60,
                "trigger": "manual",
                "stock_location_ids": [Command.set(self.shelf.ids)],
            }
        )
        wizard.with_context(active_id=self.old_paint.id).do_create()
        self.env.flush_all()

    def _shots_after(self):
        return [
            {
                "path": "/odoo/replenishment",
                "name": "07_reaprovizionare.png",
                "wait": ".o_list_view",
                "timeout": 60000,
                "eval": CLEAR_FILTERS,
                "highlight": [
                    "th[data-name='location_id']",
                    "th[data-name='product_min_qty']",
                    "th[data-name='product_max_qty']",
                    "th[data-name='route_id']",
                ],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots_before(), hide_systray=True)
        self._apply_actions()
        self.capture_screenshots(self._shots_after(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots_before(), hide_systray=True, lang="en_US")
        self._apply_actions()
        self.capture_screenshots(self._shots_after(), hide_systray=True, lang="en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        return [
            {
                "goto": f"action={self.act_products}&menu_id={self.menu_products}&model=product.template&view_type=form",
                "wait": ".o_form_view",
                "timeout": 60000,
            },
            {"caption": "A new product starts with its name", "type": "Masking tape 24 mm", "into": "name"},
            {"caption": "Track Inventory is on by default", "move": "div[name='is_storable']", "hold": 1500},
            {"caption": "Save it, nothing else to do", "click": ".o_form_button_save", "hold": 1500},
            # la 1120 px, butoanele inteligente în plus intră în meniul „More”
            {"caption": "A reorder rule waits in every warehouse", "click": "button:has-text('More')", "hold": 800},
            {
                "move": "button[name='action_view_orderpoints']",
                "click": "button[name='action_view_orderpoints']",
                "wait_after": ".o_list_view",
                "hold": 600,
            },
            {
                "caption": "Ready for the minimum and maximum quantities",
                "move": "th[data-name='product_min_qty']",
                "hold": 2500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
