# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Recepție pe note de recepție", în RO (fișa) și EN
# (readme/USAGE.md), pe planul de conturi românesc (`setup_country("ro")`), plus GIF-ul demo (EN).
#
# Seed: comanda P00101 (Beta Mobila SRL: 10 scaune + 4 birouri), din care s-au recepționat 4 scaune;
# restul așteaptă în recepția ulterioară. În flux: P00101 se mută pe cererea doar RFQ P00102,
# nota de recepție P00103 (4 scaune + 4 birouri, avizul AV-2026-118) o consumă la confirmare, iar
# nota P00104 (2 scaune + 1 birou) depășește ce a rămas și se confirmă cu „Ignoră cantitățile".
# P00105 este o cerere doar RFQ introdusă manual, încă în ciornă.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i l10n_ro,deltatech_reception_note,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import json
import unittest

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


def _do_action(action, clear=True):
    """JS: deschide o acțiune; fără `clear`, peste ecranul curent (ex. asistentul peste comandă)."""
    options = json.dumps({"clearBreadcrumbs": clear})
    return f"odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)}, {options})"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestReceptionNoteScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_reception_note"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        env = cls.env
        cls.prepare_ro_company()
        company = env.company
        groups = [env.ref(xmlid).id for xmlid in ("stock.group_stock_manager", "purchase.group_purchase_manager")]
        # utilizatorul testului face seed-ul (autorul mesajelor din chatter), admin face capturile
        env.user.write({"name": "Andrei Popescu", "group_ids": [Command.link(group) for group in groups]})
        env.ref("base.user_admin").write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                "name": "Maria Ionescu",
                "group_ids": [Command.link(group) for group in groups],
            }
        )

        tax_purchase = env["account.tax"].search(
            [("type_tax_use", "=", "purchase"), ("amount", "=", 21.0), ("company_id", "=", company.id)], limit=1
        )
        product_vals = {
            "is_storable": True,
            "purchase_method": "receive",
            "supplier_taxes_id": [Command.set(tax_purchase.ids)],
        }
        cls.chair = env["product.product"].create(
            {"name": "Scaun ergonomic Nova", "default_code": "SCN-01", "standard_price": 300.0, **product_vals}
        )
        cls.desk = env["product.product"].create(
            {"name": "Birou reglabil Flex", "default_code": "BRF-01", "standard_price": 800.0, **product_vals}
        )
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        # depozitul companiei de test are nume tehnic (company_1_data / compa)
        warehouse.write({"name": "Depozit central", "code": "DC"})
        in_type = warehouse.in_type_id
        for lang, name in {"ro_RO": "Recepții", "en_US": "Receipts"}.items():
            in_type.with_context(lang=lang).name = name
        # numerele recepțiilor stabile între capturile RO și EN (secvențele standard nu se anulează)
        in_type.sequence_id.implementation = "no_gap"

        ro = env.ref("base.ro").id
        cls.beta = env["res.partner"].create(
            {"name": "Beta Mobila SRL", "is_company": True, "country_id": ro, "lang": "ro_RO"}
        )

        # comanda normală, recepționată parțial: 4 scaune din 10; restul rămâne în recepția ulterioară
        cls.order = cls._purchase("P00101", [(cls.chair, 10.0, 300.0), (cls.desk, 4.0, 800.0)])
        cls.order.button_confirm()
        receipt = cls.order.picking_ids
        for move in receipt.move_ids:
            move.quantity = 4.0 if move.product_id == cls.chair else 0.0
        receipt.move_ids.picked = True
        receipt.with_context(skip_backorder=True).button_validate()
        env.flush_all()

    @classmethod
    def _purchase(cls, name, lines, **vals):
        return cls.env["purchase.order"].create(
            {
                "name": name,
                "partner_id": cls.beta.id,
                "user_id": cls.env.ref("base.user_admin").id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_qty": qty,
                            "price_unit": price,
                            "date_planned": fields.Datetime.now(),
                        }
                    )
                    for product, qty, price in lines
                ],
                **vals,
            }
        )

    def _create_rfq_only(self):
        """Asistentul Creează notă de recepție, rulat pe P00101; cererea doar RFQ primește numărul P00102."""
        self.env["reception.note.create"].with_context(active_ids=self.order.ids, active_model="purchase.order").create(
            {}
        ).do_create_reception_note()
        rfq = self.env["purchase.order"].search(
            [("reception_type", "=", "rfq_only"), ("partner_id", "=", self.beta.id)], order="id desc", limit=1
        )
        rfq.name = "P00102"
        return rfq

    def _po_url(self, order):
        menu = self.env.ref("purchase.menu_purchase_root")
        return f"id={order.id}&model=purchase.order&view_type=form&menu_id={menu.id}"

    def _menu_action(self, xmlid_action, xmlid_menu):
        action = self.env.ref(xmlid_action)
        menu = self.env.ref(xmlid_menu)
        return f"action={action.id}&menu_id={menu.id}"

    def _shots_order(self):
        # acțiunea reală din Acțiuni, cu titlul ei, deschisă peste comandă
        context = {"active_ids": self.order.ids, "active_id": self.order.id, "active_model": "purchase.order"}
        wizard = (
            "odoo.__WOWL_DEBUG__.root.env.services.action.doAction("
            f"'deltatech_reception_note.action_reception_note_create', {{additionalContext: {json.dumps(context)}}})"
        )
        return [
            {
                "url": self._po_url(self.order),
                "name": "01_comanda_normala.png",
                "wait": ".o_form_view div[name='order_line'] .o_data_row",
                "highlight": ["div[name='reception_type']", "div[name='order_line'] td[name='qty_received']"],
            },
            {
                "url": self._po_url(self.order),
                "name": "02_asistent_creare_nota.png",
                "wait": ".o_form_view div[name='order_line'] .o_data_row",
                "eval": wizard,
                "eval_wait": 2000,
                "highlight": [".modal button[name='do_create_reception_note']"],
            },
        ]

    def _shots_rfq(self, rfq, rfq_manual, note):
        return [
            {
                "url": self._po_url(rfq),
                "name": "03_rfq_doar_cereri.png",
                "wait": ".o_form_view div[name='order_line'] .o_data_row",
                "highlight": [
                    "div[name='reception_type']",
                    "div[name='date_sent']",
                    ".o_statusbar_status",
                    "div[name='order_line'] td[name='product_qty']",
                ],
            },
            {
                "url": self._po_url(rfq_manual),
                "name": "04_rfq_manual_setare_trimis.png",
                "wait": ".o_form_view button[name='set_sent']",
                "highlight": ["div[name='reception_type']", "button[name='set_sent']"],
            },
            {
                "url": self._menu_action(
                    "deltatech_reception_note.prepare_reception_note_action",
                    "deltatech_reception_note.menu_action_reception_note_prepare",
                ),
                "name": "05_lista_note_receptie.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": [".o_data_row td[name='name']"],
            },
            {
                "url": self._po_url(note),
                "name": "06_nota_receptie.png",
                "wait": ".o_form_view div[name='order_line'] .o_data_row",
                "highlight": [
                    "div[name='reception_type']",
                    "div[name='delivery_note_no']",
                    "div[name='ignore_quantities']",
                    "button#draft_confirm",
                ],
            },
        ]

    def _shots_consumed(self, rfq, note_over):
        arrive = self._menu_action(
            "deltatech_reception_note.view_reception_assigned_action",
            "deltatech_reception_note.menu_action_reception_note_view",
        )
        return [
            {
                "url": self._po_url(rfq),
                "name": "07_rfq_consumat.png",
                "wait": ".o_form_view div[name='order_line'] .o_data_row",
                "highlight": ["div[name='order_line'] td[name='product_qty']"],
            },
            {
                "url": arrive,
                "name": "08_receptii_pe_drum.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": [".o_data_row td[name='origin']", ".o_data_row td[name='state']"],
            },
            {
                "url": self._po_url(note_over),
                "name": "09_eroare_cantitate.png",
                "wait": ".o_form_view button#draft_confirm",
                "click_btn": "button#draft_confirm",
                "wait_after": ".modal .modal-body",
                "settle": 1500,
                "highlight": [".modal .modal-body"],
            },
        ]

    def _shots_forced(self, note_over):
        # filtrele Goale / Negoale sunt în căutarea cererilor de ofertă (Comenzi -> Cereri de ofertă)
        rfq_action = self.env.ref("purchase.purchase_rfq")
        rfq_menu = self.env.ref("purchase.menu_purchase_rfq")
        return [
            {
                "url": self._po_url(note_over),
                "name": "10_cantitati_fortate.png",
                "wait": ".o_form_view .o-mail-Message",
                "hide_chatter": False,
                "highlight": ["div[name='ignore_quantities']", ".o-mail-Message .o-mail-Message-body"],
            },
            {
                "url": f"action={rfq_action.id}&menu_id={rfq_menu.id}",
                "name": "11_rfq_goale.png",
                "wait": ".o_list_view",
                "eval": (
                    "odoo.__WOWL_DEBUG__.root.env.services.action.doAction('purchase.purchase_rfq', "
                    "{additionalContext: {search_default_empty: 1}, clearBreadcrumbs: true})"
                ),
                "eval_wait": 2500,
                "highlight": [".o_searchview_facet", ".o_data_row td[name='name']"],
            },
            {
                "url": self._menu_action(
                    "deltatech_reception_note.view_receptions",
                    "deltatech_reception_note.menu_action_reception_view",
                ),
                "name": "12_receptii_de_facturat.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": [".o_data_row td[name='state']"],
            },
        ]

    def _capture(self, lang):
        env = self.env(context=dict(self.env.context, lang=lang))
        self.capture_screenshots(self._shots_order(), lang=lang)

        rfq = self._create_rfq_only()
        self.assertEqual(rfq.state, "sent")
        self.assertEqual(rfq.order_line.mapped("product_qty"), [6.0, 4.0])
        self.assertEqual(self.order.picking_ids.filtered(lambda p: p.state != "done").mapped("state"), ["cancel"])
        rfq_manual = self._purchase("P00105", [(self.chair, 5.0, 300.0)], reception_type="rfq_only")
        note = self._purchase(
            "P00103",
            [(self.chair, 4.0, 300.0), (self.desk, 4.0, 800.0)],
            reception_type="note",
            delivery_note_no="AV-2026-118",
        )
        self.env.flush_all()
        self.capture_screenshots(self._shots_rfq(rfq, rfq_manual, note), lang=lang)

        note.button_confirm()
        self.assertEqual(rfq.order_line.mapped("product_qty"), [2.0, 0.0])
        note_over = self._purchase(
            "P00104",
            [(self.chair, 2.0, 300.0), (self.desk, 1.0, 800.0)],
            reception_type="note",
            delivery_note_no="AV-2026-131",
        )
        self.env.flush_all()
        self.capture_screenshots(self._shots_consumed(rfq, note_over), lang=lang)

        # mesajul din chatter se traduce la postare: confirmarea rulează în limba capturii
        note_over = env["purchase.order"].browse(note_over.id)
        note_over.ignore_quantities = True
        note_over.button_confirm()
        self.assertTrue(rfq.is_empty)
        receipt = note.picking_ids
        for move in receipt.move_ids:
            move.quantity = move.product_uom_qty
        receipt.move_ids.picked = True
        receipt.button_validate()
        self.assertEqual(receipt.state, "done")
        self.env.flush_all()
        self.capture_screenshots(self._shots_forced(note_over), lang=lang)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    def _gif_steps(self):
        return [
            {"goto": self._po_url(self.order), "wait": ".o_form_view div[name='order_line'] .o_data_row"},
            {
                "caption": "A purchase order still waits for part of its goods",
                "move": "div[name='order_line']",
                "hold": 1800,
            },
            {
                "caption": "Its open quantities move to an RFQ-only order",
                "click": ".o_cp_action_menus button",
                "wait_after": ".o-dropdown--menu",
            },
            {
                "click": ".o-dropdown--menu .o-dropdown-item:has-text('Create reception note')",
                "wait_after": ".modal button[name='do_create_reception_note']",
            },
            {"click": ".modal button[name='do_create_reception_note']", "hold": 800},
            {
                "goto": self._menu_action(
                    "deltatech_reception_note.prepare_reception_note_action",
                    "deltatech_reception_note.menu_action_reception_note_prepare",
                ),
                "wait": ".o_list_view, .o_view_nocontent",
            },
            {
                "caption": "The delivery arrives on a reception note",
                "click": ".o_list_button_add",
                "wait_after": ".o_form_view",
            },
            {"type": "Beta Mobila", "into": "partner_id"},
            {
                "wait": ".o-autocomplete--dropdown-menu",
                "click": ".o-autocomplete--dropdown-item:has-text('Beta Mobila SRL')",
            },
            {"caption": "with the vendor's delivery note number", "type": "AV-2026-118", "into": "delivery_note_no"},
            {
                "caption": "and the products received",
                "click": "div[name='order_line'] .o_field_x2many_list_row_add a",
                "wait_after": "div[name='order_line'] .o_selected_row",
            },
            {"type": "Scaun ergonomic", "into": "div[name='order_line'] .o_selected_row td[name='product_id'] input"},
            {
                "wait": ".o-autocomplete--dropdown-menu",
                "click": ".o-autocomplete--dropdown-item:has-text('Scaun ergonomic Nova')",
            },
            {"type": "4", "into": "div[name='order_line'] .o_selected_row td[name='product_qty'] input", "clear": True},
            {"press": "Tab", "hold": 600},
            {
                "caption": "On confirmation it takes the quantities from the RFQ",
                "click": "button#draft_confirm",
                "wait_after": "button[name='action_view_picking']",
                "hold": 1800,
            },
            {
                "eval": _do_action(
                    {
                        "type": "ir.actions.act_window",
                        "name": "RFQ only",
                        "res_model": "purchase.order",
                        "views": [[False, "list"], [False, "form"]],
                        "domain": [["reception_type", "=", "rfq_only"]],
                    }
                ),
            },
            {
                "wait": ".o_list_view .o_data_row",
                "click": ".o_data_row td[name='name']",
                "wait_after": ".o_form_view div[name='order_line']",
            },
            {
                "caption": "and leaves only what is still to come",
                "move": "div[name='order_line'] td[name='product_qty']",
                "hold": 2500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # pagina de Apps a suitei deltatech e în engleză -> static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US")
