# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Transfer automat la confirmarea comenzii de vânzare" — generate în
# timpul testelor, pe compania „Demo Distribuție SRL": în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md.
#
# Seedează două depozite (București: depozitul comenzii, Cluj: depozitul sursă), un tip de operație
# pentru transferul automat și trei produse. La București, cablul are tot stocul rezervat pentru o
# comandă anterioară. Comanda nouă e capturată în Ciornă, apoi confirmată: transferul cere de la
# Cluj doar cantitățile lipsă (cablul rezervat altei comenzi nu e considerat disponibil).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_sale_transfer,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_transfer:TestSaleTransferScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleTransferScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_transfer"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        cls.company = company
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        groups = [
            "sales_team.group_sale_manager",
            "stock.group_stock_manager",
            "stock.group_stock_multi_locations",
            "stock.group_stock_multi_warehouses",
        ]
        admin.group_ids = [Command.link(env.ref(xmlid).id) for xmlid in groups]

        cls.wh_buc = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.wh_buc.write({"name": "Depozit București", "code": "BUC"})
        cls.wh_cluj = env["stock.warehouse"].create({"name": "Depozit Cluj", "code": "CLJ", "company_id": company.id})
        # tipurile de operație ale depozitului creat aici au doar numele EN: preiau traducerea RO
        # de la cele ale depozitului București, ca formularul Cluj să fie în aceeași limbă
        for field in ("int_type_id", "in_type_id", "out_type_id"):
            name_ro = cls.wh_buc[field].with_context(lang="ro_RO").name
            cls.wh_cluj[field].with_context(lang="ro_RO").name = name_ro
        env.ref("base.RON").active = True
        cls.pricelist = env["product.pricelist"].create(
            {"name": "Listă de prețuri RON", "currency_id": env.ref("base.RON").id, "company_id": company.id}
        )
        stock_buc = cls.wh_buc.lot_stock_id
        stock_cluj = cls.wh_cluj.lot_stock_id

        cls.transfer_type = env["stock.picking.type"].create(
            {
                "name": "Aprovizionare comenzi",
                "code": "internal",
                "sequence_code": "APC",
                "warehouse_id": cls.wh_cluj.id,
                "company_id": company.id,
                "default_location_src_id": stock_cluj.id,
                "default_location_dest_id": stock_buc.id,
            }
        )
        cls.wh_cluj.pick_type_auto_transfer_id = cls.transfer_type

        # secvențe no_gap: se anulează odată cu testul, deci numerele (S00002, CLJ/APC/00001)
        # sunt aceleași pe capturile RO și EN, la fiecare rulare
        cls.transfer_type.sequence_id.write({"implementation": "no_gap"})
        env["ir.sequence"].search([("code", "=", "sale.order")]).write({"implementation": "no_gap"})

        # TVA 21% din planul RO, dacă e încărcat; altfel o taxă echivalentă, doar pentru capturi
        cls.vat = env["account.tax"].search(
            [("company_id", "=", company.id), ("type_tax_use", "=", "sale"), ("amount", "=", 21.0)], limit=1
        ) or env["account.tax"].create(
            {
                "name": "TVA 21%",
                "amount": 21.0,
                "type_tax_use": "sale",
                "company_id": company.id,
                "tax_group_id": env["account.tax.group"].create({"name": "TVA 21%", "company_id": company.id}).id,
            }
        )

        def product(name, code, price, cost):
            return env["product.product"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "is_storable": True,
                    "list_price": price,
                    "standard_price": cost,
                    "taxes_id": [Command.set(cls.vat.ids)],
                    "supplier_taxes_id": [Command.clear()],
                }
            )

        cls.cable = product("Cablu NYM 3x2,5 mm² (rolă 100 m)", "CBL-325", 520.0, 410.0)
        cls.switch = product("Întrerupător simplu alb", "INT-01", 14.0, 9.5)
        cls.socket = product("Priză dublă cu împământare", "PRZ-02", 21.0, 14.0)
        for prod, location, qty in (
            (cls.cable, stock_buc, 10),
            (cls.switch, stock_buc, 100),
            (cls.socket, stock_buc, 20),
            (cls.cable, stock_cluj, 40),
            (cls.switch, stock_cluj, 200),
            (cls.socket, stock_cluj, 100),
        ):
            env["stock.quant"]._update_available_quantity(prod, location, qty)

        partner = env["res.partner"]
        cls.customer_prev = partner.create({"name": "Construct Grup SRL", "is_company": True})
        cls.customer = partner.create({"name": "Electro Instal SRL", "is_company": True, "city": "București"})

        # comanda anterioară: rezervă tot cablul de la București (S00001), fără transfer
        cls.order_prev = cls._order(env, cls.customer_prev, [(cls.cable, 10)])
        cls.order_prev.action_confirm()
        env.flush_all()

    @classmethod
    def _order(cls, env, customer, lines):
        return env["sale.order"].create(
            {
                "partner_id": customer.id,
                "company_id": cls.company.id,
                "warehouse_id": cls.wh_buc.id,
                "pricelist_id": cls.pricelist.id,
                "order_line": [Command.create({"product_id": prod.id, "product_uom_qty": qty}) for prod, qty in lines],
            }
        )

    def _seed_draft(self, lang):
        """Comanda nouă, în Ciornă (pasul 3)."""
        env = self.env(context=dict(self.env.context, lang=lang))
        self.order = self._order(env, self.customer, [(self.cable, 5), (self.switch, 60), (self.socket, 50)])
        env.flush_all()

    def _seed_confirmed(self, lang):
        """Comanda confirmată în limba capturilor: mesajele modulului din chatter se traduc la
        postare, în limba utilizatorului care confirmă (pașii 4 și 5)."""
        env = self.env(context=dict(self.env.context, lang=lang))
        self.order.with_env(env).with_context(confirm_transfer=False).action_confirm()
        self.transfer = env["stock.picking"].search(
            [("origin", "=", self.order.name), ("picking_type_id", "=", self.transfer_type.id)]
        )
        env.flush_all()

    def _url(self, action_xmlid, menu_xmlid, model, res_id=None, view_type="form"):
        action = self.env.ref(action_xmlid)
        menu = self.env.ref(menu_xmlid)
        url = f"action={action.id}&menu_id={menu.id}&model={model}&view_type={view_type}"
        return f"{url}&id={res_id}" if res_id else url

    def _warehouse_shot(self, warehouse, name, field):
        # câmpurile modulului stau în tabul „Informații tehnice", vizibil doar în modul dezvoltator
        url = self._url(
            "stock.action_warehouse_form", "stock.menu_action_warehouse_form", "stock.warehouse", warehouse.id
        )
        return {
            "path": f"/web?debug=1#{url}",
            "name": name,
            "wait": ".o_form_view",
            "click_tab": {"ro_RO": "Informații tehnice", "en_US": "Technical Information"},
            "highlight": [f"div[name='{field}']"],
        }

    def _order_url(self):
        return self._url("sale.action_orders", "sale.menu_sale_order", "sale.order", self.order.id)

    def _shots_config(self):
        return [
            self._warehouse_shot(self.wh_cluj, "01_depozit_sursa_tip_transfer.png", "pick_type_auto_transfer_id"),
            self._warehouse_shot(self.wh_buc, "02_depozit_comanda_grupare.png", "group_transfer_with_delivery"),
            {
                "url": self._order_url(),
                "name": "03_comanda_ciorna_stoc_insuficient.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='order_line'] td[name='product_uom_qty']", "button[name='action_confirm']"],
            },
        ]

    def _shots_confirmed(self):
        message = ".o-mail-Message:has-text('transfer')"
        return [
            {
                "url": self._order_url(),
                "name": "04_comanda_confirmata_mesaj_transfer.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "highlight": [message],
            },
            {
                "url": self._url(
                    "stock.action_picking_tree_internal", "stock.int_picking", "stock.picking", self.transfer.id
                ),
                "name": "05_transfer_generat.png",
                "wait": ".o-mail-Message",
                "hide_chatter": False,
                "highlight": [
                    "div[name='location_id']",
                    "div[name='move_ids'] td[name='product_uom_qty']",
                    "div[name='origin']",
                ],
            },
        ]

    def _capture(self, lang):
        self._seed_draft(lang)
        self.capture_screenshots(self._shots_config(), hide_systray=True, lang=lang)
        self._seed_confirmed(lang)
        self.assertEqual(
            sorted(self.transfer.move_ids.mapped(lambda m: (m.product_id.default_code, m.product_uom_qty))),
            [("CBL-325", 5.0), ("PRZ-02", 30.0)],
        )
        self.capture_screenshots(self._shots_confirmed(), hide_systray=True, lang=lang)

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._capture("ro_RO")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._capture("en_US")
