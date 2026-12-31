# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Extragerea din stoc după prioritatea locațiilor" — generate în timpul
# testelor, în RO (fișă) și EN (readme/USAGE.md), plus GIF-ul demo EN pentru pagina de Apps.
#
# Seed: depozitul companiei cu trei sublocații interne (Raft A - acces rapid, Raft B, Mezanin -
# rezervă), categoria „Consumabile depozit" cu strategia de extragere Prioritate și trei reguli de
# plasare: regula pe produs spre Raft A (secvența 1) și două reguli pe categorie spre Raft B
# (secvența 5) și Mezanin (secvența 10). Articolul „Șurub M6 x 20 (cutie 100 buc)" are câte
# 10 cutii în fiecare locație. O livrare de 15 cutii rezervă 10 din Raft A și 5 din Raft B.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_stock_removal_priority,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots/deltatech_stock_removal_priority --stop-after-init
from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestRemovalPriorityScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_stock_removal_priority"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.activate_ro_lang()
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        for xmlid in ("stock.group_stock_manager", "stock.group_stock_multi_locations"):
            group = env.ref(xmlid)
            admin.group_ids = [Command.link(group.id)]
            env.user.group_ids = [Command.link(group.id)]

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        cls.warehouse = warehouse
        stock = warehouse.lot_stock_id

        def location(name):
            return env["stock.location"].create({"name": name, "usage": "internal", "location_id": stock.id})

        cls.loc_a = location("Raft A - acces rapid")
        cls.loc_b = location("Raft B")
        cls.loc_c = location("Mezanin - rezervă")

        cls.category = env["product.category"].create(
            {
                "name": "Consumabile depozit",
                "removal_strategy_id": env.ref("deltatech_stock_removal_priority.removal_priority").id,
            }
        )
        cls.product = env["product.product"].create(
            {
                "name": "Șurub M6 x 20 (cutie 100 buc)",
                "type": "consu",
                "is_storable": True,
                "categ_id": cls.category.id,
            }
        )
        rules = env["stock.putaway.rule"]
        rules.create(
            {
                "product_id": cls.product.id,
                "location_in_id": stock.id,
                "location_out_id": cls.loc_a.id,
                "sequence": 1,
            }
        )
        for loc, seq in ((cls.loc_b, 5), (cls.loc_c, 10)):
            rules.create(
                {"category_id": cls.category.id, "location_in_id": stock.id, "location_out_id": loc.id, "sequence": seq}
            )

        for loc in (cls.loc_c, cls.loc_b, cls.loc_a):
            env["stock.quant"]._update_available_quantity(cls.product, loc, 10)

        customer = env["res.partner"].create({"name": "Client Demo Construcții SRL"})
        cls.picking = env["stock.picking"].create(
            {
                "partner_id": customer.id,
                "picking_type_id": warehouse.out_type_id.id,
                "location_id": stock.id,
                "location_dest_id": env.ref("stock.stock_location_customers").id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": cls.product.id,
                            "product_uom_qty": 15,
                            "uom_id": cls.product.uom_id.id,
                            "location_id": stock.id,
                            "location_dest_id": env.ref("stock.stock_location_customers").id,
                        }
                    )
                ],
            }
        )
        cls.picking.action_confirm()
        cls.picking.action_assign()
        env.flush_all()

    def _shots(self):
        env = self.env
        putaway_action = env.ref("stock.action_putaway_tree")
        putaway_menu = env.ref("stock.menu_putaway")
        categ_action = env.ref("product.product_category_action_form")
        categ_menu = env.ref("stock.menu_product_category_config_stock")
        product_action = env.ref("stock.product_template_action_product")
        picking_action = env.ref("stock.action_picking_tree_all")
        tmpl = self.product.product_tmpl_id
        return [
            {
                "url": f"action={putaway_action.id}&menu_id={putaway_menu.id}&model=stock.putaway.rule&view_type=list",
                "name": "01_reguli_plasare.png",
                "wait": ".o_list_view",
                "highlight": ["th[data-name='location_out_id']"],
            },
            {
                "url": (
                    f"id={self.category.id}&action={categ_action.id}&menu_id={categ_menu.id}"
                    "&model=product.category&view_type=form"
                ),
                "name": "02_categorie_prioritate.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='removal_strategy_id']"],
            },
            {
                "url": f"id={tmpl.id}&action={product_action.id}&model=product.template&view_type=form",
                "name": "03_stoc_pe_locatii.png",
                "wait": ".o_form_view",
                "click_btn": "[name='action_open_quants']",
                "wait_after": ".o_list_view",
                # regulă CSS, nu stil pe element: lista Owl își recalculează lățimile la re-randare
                "eval": (
                    "const st = document.createElement('style');"
                    " st.textContent = '.o_list_view th.o_list_number_th"
                    " { width: 190px !important; min-width: 190px !important; }';"
                    " document.head.appendChild(st);"
                ),
                "settle": 2500,
                "highlight": ["th[data-name='reserved_quantity']"],
            },
            {
                "url": f"id={self.picking.id}&action={picking_action.id}&model=stock.picking&view_type=form",
                "name": "04_livrare_rezervata.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_show_details']",
                "wait_after": ".modal .o_list_view",
                "settle": 2500,
                "highlight": [".modal th[data-name='quant_id']"],
            },
        ]

    def _gif_steps(self):
        env = self.env
        putaway_action = env.ref("stock.action_putaway_tree")
        categ_action = env.ref("product.product_category_action_form")
        picking_action = env.ref("stock.action_picking_tree_all")
        return [
            {
                "goto": f"action={putaway_action.id}&model=stock.putaway.rule&view_type=list",
                "wait": ".o_list_view",
                "caption": "Putaway rules: the order of the rows is the picking priority",
                "move": "th[data-name='location_out_id']",
                "hold": 2500,
            },
            {
                "goto": f"id={self.category.id}&action={categ_action.id}&model=product.category&view_type=form",
                "wait": ".o_form_view",
                "caption": "The product category uses the Priority removal strategy",
                "move": "div[name='removal_strategy_id']",
                "hold": 2500,
            },
            {
                "goto": f"id={self.picking.id}&action={picking_action.id}&model=stock.picking&view_type=form",
                "wait": ".o_form_view",
                "caption": "A delivery of 15 boxes is reserved",
                "hold": 1500,
            },
            {
                "click": "button[name='action_show_details']",
                "wait_after": ".modal .o_list_view",
                "caption": "10 boxes from Shelf A (priority 1), 5 from Shelf B (priority 5)",
                "hold": 3500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def _english_names(self):
        # pe capturile EN (pagina de Apps) datele demo apar tot în engleză
        self.loc_a.name = "Shelf A - fast access"
        self.loc_b.name = "Shelf B"
        self.loc_c.name = "Mezzanine - reserve"
        self.category.name = "Warehouse consumables"
        self.product.name = "Screw M6 x 20 (box of 100)"
        self.picking.partner_id.name = "Demo Construction Ltd"
        self.env.flush_all()

    def test_capture_usage(self):
        self._english_names()
        self.capture_screenshots(self._shots(), lang="en_US")

    def test_capture_gif(self):
        self._english_names()
        self.capture_gif(self._gif_steps(), lang="en_US")
