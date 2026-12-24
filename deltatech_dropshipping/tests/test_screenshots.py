# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Livrare directă: adresa de livrare pe transfer și avertismentul de
# preț” — generate în timpul testelor, pe compania „Demo Distribuție SRL” în RON, în RO.
#
# Seedează: un produs cu ruta Livrare directă și un furnizor cu preț de achiziție mai mare decât
# prețul de vânzare; o comandă de vânzare confirmată, cu adresă de livrare separată (generează
# comanda de achiziție cu avertisment); comanda de achiziție confirmată (generează transferul de
# livrare directă); o recepție obișnuită, fără comandă de vânzare, pentru comparație în listă.
#
# Rulare:
#   <python> /opt/odoo20/odoo/odoo-bin -c /etc/odoo20.conf -d <db> \
#       -i deltatech_dropshipping,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_dropshipping:TestDropshippingScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


@tagged("-at_install", "post_install", "fise_screenshots")
class TestDropshippingScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_dropshipping"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Distribuție SRL")
        company = cls.env.company
        admin = cls.env.ref("base.user_admin")
        admin.write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                # „Adresă livrare” pe comanda de vânzare apare doar cu adresele de livrare activate
                "group_ids": [Command.link(cls.env.ref("account.group_delivery_invoice_address").id)],
            }
        )

        # utilizatorul contabil al bazei de test nu are drepturi pe Vânzări și Achiziții
        env = cls.env(su=True)
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit central", "code": "DEP"})
        ro = env.ref("base.ro").id
        cls.vendor = env["res.partner"].create({"name": "Furnizor Electrocasnice SRL", "country_id": ro})
        cls.customer = env["res.partner"].create(
            {
                "name": "Client Retail SRL",
                "country_id": ro,
                "street": "Bd. Eroilor nr. 20",
                "city": "Brașov",
            }
        )
        cls.shipping = env["res.partner"].create(
            {
                "name": "Punct de lucru Sibiu",
                "parent_id": cls.customer.id,
                "type": "delivery",
                "street": "Str. Morii nr. 7",
                "city": "Sibiu",
                "country_id": ro,
            }
        )
        route = env.ref("stock_dropshipping.route_drop_shipping")
        route.active = True
        # prețul de achiziție (120) e mai mare decât prețul de vânzare (100): apare avertismentul
        cls.product = env["product.product"].create(
            {
                "name": "Aspirator robot R5",
                "type": "consu",
                "list_price": 100.0,
                "route_ids": [Command.set(route.ids)],
                "seller_ids": [Command.create({"partner_id": cls.vendor.id, "price": 120.0})],
            }
        )

        # 1. comanda de vânzare confirmată, cu adresa de livrare a punctului de lucru
        cls.sale = env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
                "partner_shipping_id": cls.shipping.id,
                "order_line": [Command.create({"product_id": cls.product.id, "product_uom_qty": 2})],
            }
        )
        cls.sale.action_confirm()
        # 2. comanda de achiziție generată de ruta de livrare directă
        cls.purchase = cls.sale._get_purchase_orders()
        cls.purchase.ensure_one()
        cls.purchase.partner_ref = "FE-2026-0412"
        # 3. comanda de achiziție confirmată generează transferul de livrare directă; avertismentul
        # se calculează în orice stare, deci rămâne vizibil și pe comanda confirmată
        cls.purchase.button_confirm()
        cls.dropship = cls.purchase.picking_ids
        # 4. o recepție obișnuită, fără comandă de vânzare: „Livrare la” este adresa depozitului
        receipt_order = env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "order_line": [Command.create({"product_id": cls.product.id, "product_qty": 5, "price_unit": 95.0})],
            }
        )
        receipt_order.button_confirm()

    def _shots(self):
        return [
            # 1. Comanda de vânzare confirmată: adresa de livrare și butonul inteligent al achiziției
            {
                "url": f"id={self.sale.id}&model=sale.order&view_type=form",
                "name": "01_comanda_vanzare_adresa_livrare.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='partner_shipping_id']", "button[name='action_view_purchase_orders']"],
                "settle": 2000,
            },
            # 2. Comanda de achiziție generată: chenarul galben cu avertismentul de preț
            {
                "url": f"id={self.purchase.id}&model=purchase.order&view_type=form",
                "name": "02_avertisment_pret_achizitie.png",
                "wait": ".o_form_view",
                "highlight": [".o_form_view .alert-warning", "div[name='order_line'] td[name='price_unit']"],
                "settle": 2000,
            },
            # 3. Transferul de livrare directă: câmpul „Livrare la” lângă „Contact”
            {
                "url": f"id={self.dropship.id}&model=stock.picking&view_type=form",
                "name": "03_transfer_livrare_la.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='partner_shipping_id']", "div[name='partner_id']"],
                "settle": 2000,
            },
            # 4. Lista de transferuri: coloana „Livrare la”
            {
                "url": "action=stock.action_picking_tree_all&view_type=list",
                "name": "04_lista_transferuri_livrare_la.png",
                "wait": ".o_list_view",
                "highlight": ["th[data-name='partner_shipping_id'], td[name='partner_shipping_id']"],
                "settle": 2000,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)
