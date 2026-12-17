# Copyright (C) 2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses/licenses.html)
#
# Capturi de ecran pentru fișa consultant „Proces-verbal de dezmembrare fără listă de materiale",
# generate în RO (fișă) și EN (USAGE.md), plus GIF-ul demo pentru pagina de Apps (EN).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_stock_disassembly,deltatech_doc_screenshots \
#       --test-tags=/deltatech_stock_disassembly:TestStockDisassemblyScreenshots --stop-after-init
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

COMMITTEE = "Andrei Ionescu, șef service\nMaria Popa, gestionar\nElena Stan, contabil"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestStockDisassemblyScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_stock_disassembly"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Service SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [(4, company.id)], "company_id": company.id})
        for xmlid in ("stock.group_stock_manager", "uom.group_uom", "stock.group_stock_multi_locations"):
            group = env.ref(xmlid)
            env.user.group_ids = [(4, group.id)]
            admin.group_ids = [(4, group.id)]

        def account(prefix):
            return env["account.account"].search(
                [*env["account.account"]._check_company_domain(company), ("code", "=like", f"{prefix}%")],
                order="code",
                limit=1,
            )

        def category(name, stock_account):
            return env["product.category"].create(
                {
                    "name": name,
                    "property_valuation": "real_time",
                    "property_cost_method": "average",
                    "property_stock_valuation_account_id": stock_account.id,
                    "property_account_expense_categ_id": account("607").id,
                }
            )

        goods = category("Mărfuri", account("371"))
        residual = category("Produse reziduale", account("346"))

        def product(name, categ, cost, uom=None):
            vals = {"name": name, "is_storable": True, "categ_id": categ.id, "standard_price": cost}
            if uom:
                vals["uom_id"] = uom.id
            return env["product.product"].create(vals)

        cls.laptop = product('Laptop service 15"', goods, 1000.0)
        cls.board = product("Placă de bază", goods, 500.0)
        cls.ram = product("Modul memorie RAM 8 GB", goods, 150.0)
        cls.waste = product("Deșeuri electronice", residual, 20.0, env.ref("uom.product_uom_kgm"))
        cls.case = product("Carcasă deteriorată", goods, 0.0)

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit service", "code": "SRV"})
        cls.stock_location = warehouse.lot_stock_id
        # numele locației de pierderi vine fără traducere; în capturi îl vrem în română
        env["stock.location"].search(
            [("company_id", "=", company.id), ("usage", "=", "inventory")], order="id", limit=1
        ).name = "Ajustări de inventar"
        # 2 laptopuri intrate la 1.000 lei: unul se dezmembrează, celălalt rămâne pentru ciornă
        receipt = env["stock.move"].create(
            {
                "product_id": cls.laptop.id,
                "product_uom_qty": 2,
                "price_unit": 1000.0,
                "location_id": env.ref("stock.stock_location_suppliers").id,
                "location_dest_id": cls.stock_location.id,
                "company_id": company.id,
            }
        )
        receipt._action_confirm()
        receipt.quantity = 2
        receipt.picked = True
        receipt._action_done()

        cls.done = cls._disassembly()
        cls.done.action_validate()
        cls.draft = cls._disassembly()
        env.flush_all()

        cls.act = env.ref("deltatech_stock_disassembly.action_stock_disassembly").id
        cls.menu = env.ref("deltatech_stock_disassembly.menu_stock_disassembly").id
        # aceeași listă ca butonul Mișcări de stoc, deschisă direct în vizualizarea listă
        moves = cls.done.action_view_moves()
        cls.act_moves = (
            env["ir.actions.act_window"]
            .create(
                {
                    "name": cls.done.name,
                    "res_model": "stock.move",
                    "view_mode": "list,form",
                    "domain": str(moves["domain"]),
                    "context": "{'create': False}",
                }
            )
            .id
        )

    @classmethod
    def _disassembly(cls):
        lines = [
            {"product_id": cls.board.id, "quantity": 1},
            {"product_id": cls.ram.id, "quantity": 2},
            {"product_id": cls.waste.id, "quantity": 10},
            {"product_id": cls.case.id, "quantity": 1, "line_type": "scrap"},
        ]
        return cls.env["stock.disassembly"].create(
            {
                "product_id": cls.laptop.id,
                "product_qty": 1,
                "location_id": cls.stock_location.id,
                "allocation_method": "price",
                "reason": "Laptop defect, nereparabil, dezmembrat pentru piese.",
                "committee": COMMITTEE,
                "line_ids": [Command.create(line) for line in lines],
                "date": fields.Date.context_today(cls.env["stock.disassembly"]),
            }
        )

    def _form(self, record):
        return f"action={self.act}&menu_id={self.menu}&id={record.id}&model={record._name}&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._form(self.draft),
                "name": "01_articol_dezmembrat.png",
                "wait": ".o_form_view",
                "highlight": [
                    "div[name='product_id']",
                    "div[name='value']",
                    "div[name='allocation_method']",
                ],
            },
            {
                "url": self._form(self.draft),
                "name": "02_rezultate_repartizare.png",
                "wait": ".o_form_view",
                "full": True,
                "click_tab": {"ro_RO": "Rezultate", "en_US": "Results"},
                "highlight": ["th[data-name='reference_price']", "div[name='allocated_value']"],
            },
            {
                "url": self._form(self.draft),
                "name": "03_comisie_motiv.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Comisie și motiv", "en_US": "Committee and Reason"},
                "highlight": ["div[name='reason']", "div[name='committee']"],
            },
            {
                "url": self._form(self.done),
                "name": "04_proces_verbal_validat.png",
                "wait": ".o_form_view",
                "full": True,
                "highlight": ["button[name='action_view_moves']", "button[name='action_view_account_move']"],
            },
            {
                "url": f"action={self.act_moves}&menu_id={self.menu}&view_type=list",
                "name": "05_miscari_stoc.png",
                "wait": ".o_list_view",
                "highlight": ["th[data-name='origin']", "th[data-name='state']"],
            },
            self.account_move_shot(self.done.account_move_id, "06_nota_contabila.png"),
            self.report_shot(
                "deltatech_stock_disassembly.report_stock_disassembly", self.done, "07_proces_verbal_pdf.png"
            ),
        ]

    def _set_report_lang(self, lang):
        # procesul-verbal se tipărește în limba partenerului companiei
        self.env.company.partner_id.lang = lang
        self.env.flush_all()

    def test_capture_fise(self):
        self._set_report_lang("ro_RO")
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self._set_report_lang("en_US")
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._form(self.draft), "wait": ".o_form_view"},
            {"caption": "A defective laptop is taken apart", "move": "div[name='product_id']", "hold": 1500},
            {"caption": "Its cost is shown before validation", "move": "div[name='value']", "hold": 1500},
            {
                "caption": "Each part gets a share by reference price",
                "move": "div[name='allocated_value']",
                "hold": 2000,
            },
            {"caption": "Validation moves the stock and posts one entry", "goto": self._form(self.done)},
            {"move": "button[name='action_view_account_move']", "hold": 1200},
            {"click": "button[name='action_view_account_move']", "wait_after": ".o_form_view", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
