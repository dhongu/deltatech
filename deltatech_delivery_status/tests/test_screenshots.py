# Copyright (C) 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Starea livrării și amânarea livrării până la plată" — generate în
# timpul testelor, pe compania „Demo Distribuție SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seed: furnizorul de plată Transfer bancar cu „Livrare amânată", echipa de vânzări cu opțiunea
# pentru transfer bancar și câteva comenzi confirmate: una gata de amânat manual, una amânată cu
# stoc parțial, una cu plata în așteptare (amânată automat), una plătită după confirmare
# (eliberată automat), una fără stoc și una livrată, cu starea livrării „În tranzit".
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_delivery_status,payment_custom,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_delivery_status:TestDeliveryStatusScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Aplică filtrul „Livrare amânată" din căutarea comenzilor de vânzare.
APPLY_POSTPONED_FILTER = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.o_searchview_dropdown_toggler').click();
    await sleep(800);
    const labels = ['Livrare amânată', 'Postponed delivery'];
    const item = [...document.querySelectorAll('.o_filter_menu .o-dropdown-item, .o_filter_menu .dropdown-item')]
        .find((el) => labels.includes(el.textContent.trim()));
    item.click();
    await sleep(1200);
    document.querySelector('.o_searchview_dropdown_toggler').click();
    await sleep(600);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestDeliveryStatusScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_delivery_status"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.name = "Depozit central"
        out_type = warehouse.out_type_id
        # tipul de operație creat în română nu are numele în engleză: îl dăm pentru capturile EN
        out_type.with_context(lang="en_US").name = "Delivery Orders"
        out_type.with_context(lang="ro_RO").name = "Comenzi de livrare"
        stock = warehouse.lot_stock_id

        # cota standard de TVA din RO, în locul taxei generice a planului de test
        vat_group = env["account.tax.group"].create({"name": "TVA 21%", "company_id": company.id})
        vat = env["account.tax"].create(
            {
                "name": "TVA 21%",
                "amount": 21,
                "amount_type": "percent",
                "type_tax_use": "sale",
                "tax_group_id": vat_group.id,
                "company_id": company.id,
            }
        )

        def product(name, code, qty, price):
            prod = env["product.product"].create(
                {
                    "name": name,
                    "default_code": code,
                    "type": "consu",
                    "is_storable": True,
                    "list_price": price,
                    "taxes_id": [Command.set(vat.ids)],
                }
            )
            if qty:
                env["stock.quant"]._update_available_quantity(prod, stock, qty)
            return prod

        paint = product("Vopsea lavabilă albă 15 L", "VL-15", 60, 189)
        roller = product("Trafalet 25 cm", "TR-25", 3, 35)
        tape = product("Bandă de mascare 48 mm", "BM-48", 0, 12)

        # furnizorul Transfer bancar (payment_custom): livrarea așteaptă confirmarea plății
        provider = env.ref("payment.payment_provider_transfer", raise_if_not_found=False)
        if not provider or provider.code != "custom":
            raise unittest.SkipTest("payment_custom neinstalat: lipsește furnizorul Transfer bancar")
        provider.write({"state": "enabled", "postponed_delivery": True, "company_id": company.id})
        cls.provider = provider

        # lista de prețuri în RON: cea implicită a fost creată în moneda de la instalare
        cls.pricelist = env["product.pricelist"].create(
            {"name": "Listă de prețuri RON", "currency_id": env.ref("base.RON").id, "company_id": company.id}
        )

        team = env.ref("sales_team.team_sales_department")
        team.write({"postpone_payment_transfer": True, "company_id": company.id})
        cls.team = team

        def partner(name, city):
            return env["res.partner"].create({"name": name, "is_company": True, "city": city, "lang": "ro_RO"})

        def quotation(customer, lines):
            return (
                env["sale.order"]
                .with_context(mail_create_nolog=True)
                .create(
                    {
                        "partner_id": customer.id,
                        "user_id": admin.id,
                        "team_id": team.id,
                        "pricelist_id": cls.pricelist.id,
                        "warehouse_id": warehouse.id,
                        "order_line": [
                            Command.create({"product_id": prod.id, "product_uom_qty": qty}) for prod, qty in lines
                        ],
                    }
                )
            )

        def transaction(order):
            return env["payment.transaction"].create(
                {
                    "provider_id": provider.id,
                    "payment_method_id": env.ref("payment.payment_method_unknown").id,
                    "amount": order.amount_total,
                    "currency_id": order.currency_id.id,
                    "partner_id": order.partner_id.id,
                    "sale_order_ids": [Command.set(order.ids)],
                }
            )

        # comanda de amânat manual (pașii 3 și 4)
        cls.so_manual = quotation(partner("Magazin Casa Verde SRL", "Cluj-Napoca"), [(paint, 10)])
        cls.so_manual.action_confirm()

        # comanda amânată, cu stoc doar pentru o parte (pasul 5)
        cls.so_postponed = quotation(partner("Construct Expert SRL", "Brașov"), [(paint, 5), (roller, 6)])
        cls.so_postponed.action_confirm()
        cls.so_postponed.postpone_delivery()

        # comanda cu plata prin transfer bancar în așteptare: amânată la confirmare (pasul 7)
        cls.so_pending = quotation(partner("Amenajări Interioare SRL", "Iași"), [(paint, 8)])
        transaction(cls.so_pending)._set_pending()
        cls.so_pending.action_confirm()

        # comanda plătită după confirmare: livrarea s-a eliberat singură (pasul 8)
        cls.so_paid = quotation(partner("Depozitul Nord SRL", "Bacău"), [(paint, 4)])
        tx_paid = transaction(cls.so_paid)
        tx_paid._set_pending()
        cls.so_paid.action_confirm()
        tx_paid._set_done()

        # comanda fără stoc (lista de disponibilitate, pasul 9)
        quotation(partner("Atelier Decor SRL", "Sibiu"), [(tape, 12)]).action_confirm()

        # comanda livrată, cu starea livrării venită de la curier (pasul 10)
        so_done = quotation(partner("Casa Bună Construct SRL", "Timișoara"), [(paint, 2)])
        so_done.action_confirm()
        cls.done_picking = so_done.picking_ids
        cls.done_picking.move_ids.quantity = 2
        cls.done_picking.move_ids.picked = True
        cls.done_picking.button_validate()
        cls.done_picking.delivery_state = "in_transit"
        env.flush_all()

    def _order_url(self, order=None):
        action = self.env.ref("sale.action_orders")
        menu = self.env.ref("sale.menu_sale_order")
        url = f"action={action.id}&menu_id={menu.id}&model=sale.order"
        if order:
            return f"{url}&view_type=form&id={order.id}"
        return f"{url}&view_type=list"

    def _picking_url(self, picking=None):
        action = self.env.ref("stock.action_picking_tree_outgoing")
        menu = self.env.ref("stock.out_picking")
        url = f"action={action.id}&menu_id={menu.id}&model=stock.picking"
        if picking:
            return f"{url}&view_type=form&id={picking.id}"
        return f"{url}&view_type=list"

    def _shots(self):
        provider_action = self.env.ref("payment.action_payment_provider")
        provider_menu = self.env.ref("sale.payment_provider_menu")
        team_action = self.env.ref("sales_team.crm_team_action_config")
        team_menu = self.env.ref("sale.sales_team_config")
        return [
            {
                "url": f"action={provider_action.id}&menu_id={provider_menu.id}&model=payment.provider"
                f"&view_type=form&id={self.provider.id}",
                "name": "01_furnizor_plata_livrare_amanata.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "highlight": "div[name='postponed_delivery']",
            },
            {
                "url": f"action={team_action.id}&menu_id={team_menu.id}&model=crm.team"
                f"&view_type=form&id={self.team.id}",
                "name": "02_echipa_vanzari_transfer_bancar.png",
                "wait": ".o_form_view",
                "highlight": "div[name='postpone_payment_transfer']",
            },
            {
                "url": self._order_url(self.so_manual),
                "name": "03_comanda_buton_amana.png",
                "wait": ".o_form_view",
                "highlight": "button[name='postpone_delivery']",
            },
            {
                "url": self._order_url(self.so_manual),
                "name": "04_comanda_livrare_amanata.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='postpone_delivery']",
                "wait_after": "button[name='release_delivery']",
                "highlight": ["button[name='release_delivery']", "button[name='action_view_delivery']"],
            },
            {
                "url": self._picking_url(self.so_postponed.picking_ids),
                "name": "05_livrare_amanata_disponibilitate.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='postponed']", "div[name='available_state']", ".o_statusbar_status"],
            },
            {
                "url": self._order_url(),
                "name": "06_lista_comenzi_livrare_amanata.png",
                "wait": ".o_list_view",
                "eval": APPLY_POSTPONED_FILTER,
                "highlight": {
                    "ro_RO": ".o_searchview_facet:has-text('Livrare amânată')",
                    "en_US": ".o_searchview_facet:has-text('Postponed delivery')",
                },
            },
            {
                "url": self._order_url(self.so_pending),
                "name": "07_comanda_plata_in_asteptare.png",
                "wait": ".o_form_view",
                "highlight": "button[name='release_delivery']",
            },
            {
                "url": self._picking_url(self.so_paid.picking_ids),
                "name": "08_livrare_eliberata_la_plata.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='postponed']", ".o_statusbar_status"],
            },
            {
                "url": self._picking_url(),
                "name": "09_lista_livrari_disponibilitate.png",
                "wait": ".o_list_view",
                "highlight": "th[data-name='available_state']",
            },
            {
                "url": self._picking_url(self.done_picking),
                "name": "10_livrare_stare_livrare.png",
                "wait": ".o_form_view",
                "highlight": "div[name='delivery_state']",
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._order_url(self.so_manual), "wait": ".o_form_view", "timeout": 60000},
            {"caption": "The order is confirmed, its delivery is ready", "move": ".o_statusbar_status", "hold": 2000},
            {
                "caption": "One click postpones the delivery",
                "click": "button[name='postpone_delivery']",
                "wait_after": "button[name='release_delivery']",
                "hold": 1200,
            },
            {"caption": "Release appears in its place", "move": "button[name='release_delivery']", "hold": 2000},
            {
                "caption": "The delivery waits and cannot be validated",
                "click": "button[name='action_view_delivery']",
                "wait_after": ".o_form_view .ribbon",
                "hold": 600,
            },
            {"move": ".ribbon", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
