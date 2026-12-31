# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Transfer de stoc de pe un produs pe altul" — generate în timpul
# testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seed: tipul „Transferuri interne" activ, categoria Bunuri pe cost mediu, „Gresie 60x60 gri - cod
# vechi" (GV-OLD, 50 lei) cu 10 m² în stoc și „Gresie 60x60 gri" (GV-NEW, 55 lei) fără stoc.
# Transferul GV-OLD -> GV-NEW de 4 m² se face din asistent; notele contabile apar doar dacă baza are
# planul RO și contabilitatea de stoc RO (l10n_ro_stock_account), altfel shot-urile lor se sar.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_transfer_product_to_product,l10n_ro_stock_account,\
#       deltatech_doc_screenshots --test-tags=/deltatech_transfer_product_to_product:TestTransferProductScreenshots \
#       --stop-after-init --http-port=8987 --gevent-port=8988
import json
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

MENU_XMLID = "deltatech_transfer_product_to_product.menu_transfer_product_to_product"

# Deschide meniul Operațiuni din bara de sus.
OPEN_OPERATIONS = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await sleep(800);
    document.querySelector(".o_menu_sections [data-menu-xmlid='stock.menu_stock_warehouse_mgmt']").click();
    await sleep(900);
}"""

# Deschide o acțiune (dialog) peste ecranul curent.
DO_ACTION = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await odoo.__WOWL_DEBUG__.root.env.services.action.doAction(%s);
    for (let i = 0; i < 40 && !document.querySelector('.modal .o_form_view'); i++) {
        await sleep(250);
    }
    await sleep(1500);
    if (document.activeElement) document.activeElement.blur();
    %s
}"""

# Scoate filtrele implicite din căutare, ca să se vadă și transferurile efectuate.
CLEAR_FILTERS = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await sleep(800);
    for (let i = 0; i < 10; i++) {
        const remove = document.querySelector('.o_searchview_facet .o_facet_remove');
        if (!remove) break;
        remove.click();
        await sleep(700);
    }
    await sleep(800);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestTransferProductScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_transfer_product_to_product"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in ("stock.group_stock_manager", "stock.group_stock_multi_locations"):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]
        cls.admin_env = env(user=admin, context=dict(env.context, allowed_company_ids=[company.id]))
        aenv = cls.admin_env

        cls.warehouse = aenv["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.warehouse.name = "Depozit central"
        cls.stock = cls.warehouse.lot_stock_id
        # tipul „Transferuri interne" e arhivat fără locații multiple; activ, ca să apară în meniul Transferuri
        cls.int_type = cls.warehouse.int_type_id
        cls.int_type.active = True

        goods = env.ref("product.product_category_goods", raise_if_not_found=False) or env["product.category"].search(
            [], limit=1
        )
        goods.with_company(company).property_cost_method = "average"
        cls.old_tile = aenv["product.product"].create(
            {
                "name": "Gresie 60x60 gri - cod vechi",
                "default_code": "GV-OLD",
                "type": "consu",
                "is_storable": True,
                "categ_id": goods.id,
                "standard_price": 50.0,
                "uom_id": env.ref("uom.product_uom_square_meter").id,
            }
        )
        cls.new_tile = aenv["product.product"].create(
            {
                "name": "Gresie 60x60 gri",
                "default_code": "GV-NEW",
                "type": "consu",
                "is_storable": True,
                "categ_id": goods.id,
                "standard_price": 55.0,
                "uom_id": env.ref("uom.product_uom_square_meter").id,
            }
        )
        quant = aenv["stock.quant"].create(
            {"product_id": cls.old_tile.id, "location_id": cls.stock.id, "inventory_quantity": 10}
        )
        quant.action_apply_inventory()
        # notele contabile (06/07) cer contabilitatea de stoc RO; fără l10n_ro_stock_account se sar
        ro_stock_account = env["ir.module.module"].search_count(
            [("name", "=", "l10n_ro_stock_account"), ("state", "=", "installed")]
        )
        cls.ro_accounting = bool(
            ro_stock_account
            and "account_move_id" in env["stock.move"]._fields
            and "l10n_ro_accounting" in company._fields
            and company.l10n_ro_accounting
            and company.chart_template
        )
        env.flush_all()

    # ------------------------------------------------------------------
    def _wizard_action(self, quantity):
        return {
            "type": "ir.actions.act_window",
            "res_model": "transfer.product.to.product",
            "views": [[False, "form"]],
            "target": "new",
            "context": {
                "default_from_product_id": self.old_tile.id,
                "default_location_adjustment": self.stock.id,
                "default_to_product_id": self.new_tile.id,
                "default_quantity": quantity,
            },
        }

    def _open_wizard(self, quantity, after=""):
        names = {"ro_RO": "Transfer produs în produs", "en_US": "Transfer Product to Product"}
        res = {}
        for lang, name in names.items():
            action = dict(self._wizard_action(quantity), name=name)
            res[lang] = DO_ACTION % (json.dumps(action), after)
        return res

    def _dashboard(self):
        menu = self.env.ref("stock.menu_stock_root").id
        return f"action={self.env.ref('stock.stock_picking_type_action').id}&menu_id={menu}"

    def _shots_before(self):
        return [
            {
                "url": self._dashboard(),
                "name": "01_meniu_transfer.png",
                "wait": ".o_kanban_view",
                "timeout": 60000,
                "eval": OPEN_OPERATIONS,
                "highlight": [f"[data-menu-xmlid='{MENU_XMLID}']"],
            },
            {
                "url": self._dashboard(),
                "name": "02_asistent_completat.png",
                "wait": ".o_kanban_view",
                "eval": self._open_wizard(4),
                "eval_wait": 1500,
                "highlight": [
                    ".modal div[name='from_product_id']",
                    ".modal div[name='location_adjustment']",
                    ".modal div[name='to_product_id']",
                    ".modal div[name='quantity']",
                    ".modal .alert-danger",
                    ".modal button[name='action_confirm']",
                ],
            },
        ]

    def _apply_transfer(self):
        """Ce face operatorul la pasul 2: confirmă asistentul pentru 4 m²."""
        wizard = self.admin_env["transfer.product.to.product"].create(
            {
                "from_product_id": self.old_tile.id,
                "location_adjustment": self.stock.id,
                "to_product_id": self.new_tile.id,
                "quantity": 4,
                "location_id": self.old_tile.property_stock_inventory.id,
                "operation_type": self.int_type.id,
            }
        )
        wizard.action_confirm()
        self.env.flush_all()
        pickings = self.env["stock.picking"].search([("picking_type_id", "=", self.int_type.id)], order="id")
        self.leg_out = pickings.filtered(lambda p: p.product_id == self.old_tile)[:1]
        self.leg_in = pickings.filtered(lambda p: p.product_id == self.new_tile)[:1]

    def _picking_url(self, picking):
        return (
            f"action={self.env.ref('stock.action_picking_tree_all').id}"
            f"&menu_id={self._menu()}&model=stock.picking&view_type=form&id={picking.id}"
        )

    def _menu(self):
        return self.env.ref("stock.menu_stock_root").id

    def _shots_after(self):
        shots = [
            {
                "url": f"action={self.env.ref('stock.action_picking_tree_internal').id}&menu_id={self._menu()}&view_type=list",
                "name": "03_transferuri_efectuate.png",
                "wait": ".o_list_view",
                "eval": CLEAR_FILTERS,
                "highlight": [
                    "th[data-name='location_id']",
                    "th[data-name='location_dest_id']",
                    "th[data-name='state']",
                ],
            },
            {
                "url": self._picking_url(self.leg_out),
                "name": "04_transfer_iesire.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='location_id']",
                    "div[name='location_dest_id']",
                    "div[name='move_ids'] .o_data_row td[name='product_uom_qty']",
                ],
            },
            {
                "url": self._picking_url(self.leg_in),
                "name": "05_transfer_intrare.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='location_id']",
                    "div[name='location_dest_id']",
                    "div[name='move_ids'] .o_data_row td[name='product_uom_qty']",
                ],
            },
        ]
        if self.ro_accounting:
            shots += [
                self.account_move_shot(self.leg_out.move_ids.account_move_id, "06_nota_iesire.png"),
                self.account_move_shot(self.leg_in.move_ids.account_move_id, "07_nota_intrare.png"),
            ]
        return shots

    def _backorder_shot(self):
        """Pasul 4: 8 m² cerute, doar 6 m² rămași din produsul vechi -> dialogul de transfer parțial.

        Acțiunea întoarsă de asistent e deschisă în browser, ca după Confirmă în interfață.
        """
        wizard = self.admin_env["transfer.product.to.product"].create(
            {
                "from_product_id": self.old_tile.id,
                "location_adjustment": self.stock.id,
                "to_product_id": self.new_tile.id,
                "quantity": 8,
                "location_id": self.old_tile.property_stock_inventory.id,
                "operation_type": self.int_type.id,
            }
        )
        action = wizard.action_confirm()
        self.env.flush_all()
        action = {key: action[key] for key in ("type", "name", "res_model", "view_mode", "views", "target", "context")}
        return [
            {
                "url": self._dashboard(),
                "name": "08_confirmare_backorder.png",
                "wait": ".o_kanban_view",
                "eval": DO_ACTION % (json.dumps(action, default=str), ""),
                "eval_wait": 1500,
                "highlight": [".modal button[name='process']", ".modal button[name='process_cancel_backorder']"],
            }
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots_before(), hide_systray=True)
        self._apply_transfer()
        self.capture_screenshots(self._shots_after(), hide_systray=True)
        self.capture_screenshots(self._backorder_shot(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots_before(), hide_systray=True, lang="en_US")
        self._apply_transfer()
        self.capture_screenshots(self._shots_after(), hide_systray=True, lang="en_US")
        self.capture_screenshots(self._backorder_shot(), hide_systray=True, lang="en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        def pick(field, text):
            return [
                {"type": text, "into": f".modal div[name='{field}'] input"},
                {"wait": ".o-autocomplete--dropdown-menu", "click": ".o-autocomplete--dropdown-item:first-child"},
            ]

        return [
            {"goto": self._dashboard(), "wait": ".o_kanban_view", "timeout": 60000, "hold": 600},
            {
                "caption": "Stock of one product moves to another",
                "click": ".o_menu_sections [data-menu-xmlid='stock.menu_stock_warehouse_mgmt']",
                "wait_after": f"[data-menu-xmlid='{MENU_XMLID}']",
                "hold": 600,
            },
            {"click": f"[data-menu-xmlid='{MENU_XMLID}']", "wait_after": ".modal .o_form_view", "hold": 600},
            {"caption": "Pick the product that leaves the stock"},
            *pick("from_product_id", "GV-OLD"),
            {"caption": "The stock location where it is replaced"},
            *pick("location_adjustment", "WH/Stock"),
            {"caption": "And the product that takes its place"},
            *pick("to_product_id", "GV-NEW"),
            {"type": "4", "into": ".modal div[name='quantity'] input", "clear": True, "press": "Tab", "hold": 800},
            {"caption": "A different cost is flagged before confirming", "move": ".modal .alert-danger", "hold": 2500},
            {"caption": "Two validated transfers swap the stock", "click": ".modal button[name='action_confirm']"},
            {
                "goto": f"action={self.env.ref('stock.action_picking_tree_all').id}&view_type=list",
                "wait": ".o_list_view",
                "eval": CLEAR_FILTERS,
                "hold": 2500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
