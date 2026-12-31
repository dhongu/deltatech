# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran în RO pentru fișa consultant „Starea de facturare a comenzilor cu servicii".
#
# Seedează patru comenzi confirmate: două mixte (marfă + montaj), una cu marfa nelivrată și una cu
# marfa livrată, o comandă doar cu servicii și una doar cu marfă nelivrată. Pentru reducere, două
# oferte mixte: una fără reducere și una cu 10% pe toate liniile.
#
# Captura transferului cere aplicația Inventar, deci baza se pregătește cu `sale_stock`:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_sale_invoice_status,deltatech_doc_screenshots,sale_management,sale_stock \
#       --without-demo=all --test-tags=/deltatech_sale_invoice_status:TestSaleInvoiceStatusScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Deschide asistentul de reducere din ofertă și completează 10% pe toate liniile
DISCOUNT_WIZARD_JS = """(async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    document.querySelector("button[name='action_open_discount_wizard']").click();
    await sleep(2000);
    document.querySelector(".modal input[data-value='sol_discount']").click();
    await sleep(300);
    const input = document.querySelector(".modal div[name='discount_percentage'] input");
    input.value = "10";
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
})()"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleInvoiceStatusScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_invoice_status"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if "stock.picking" not in cls.env or "picking_ids" not in cls.env["sale.order"]._fields:
            raise unittest.SkipTest("Capturile cer modulul sale_stock")
        cls.prepare_ro_company(name="RO Company")
        env = cls.env
        ro = env.ref("base.ro")
        tax_group = env["account.tax.group"].create({"name": "TVA 21%", "country_id": ro.id})
        cls.tax = env["account.tax"].create(
            {
                "name": "TVA 21%",
                "amount": 21.0,
                "amount_type": "percent",
                "type_tax_use": "sale",
                "tax_group_id": tax_group.id,
            }
        )
        common = {"taxes_id": [Command.set(cls.tax.ids)], "supplier_taxes_id": False}
        cls.goods = env["product.product"].create(
            {
                "name": "Centrală termică 24 kW",
                "type": "consu",
                "invoice_policy": "delivery",
                "list_price": 4200,
                **common,
            }
        )
        cls.service = env["product.product"].create(
            {"name": "Montaj centrală", "type": "service", "invoice_policy": "order", "list_price": 600, **common}
        )
        agro, terra, casa = env["res.partner"].create(
            [{"name": n, "country_id": ro.id} for n in ("Agro Prod SRL", "Terra Construct SRL", "Casa Verde SRL")]
        )
        cls.pricelist = env["product.pricelist"].create(
            {"name": "Listă de prețuri RON", "currency_id": env.company.currency_id.id}
        )
        # butonul Reducere de sub linii cere opțiunea de reduceri pe linie
        env.ref("base.group_user")._apply_group(env.ref("sale.group_discount_per_so_line"))
        cls.order_waiting = cls._order(agro, cls.goods | cls.service)
        cls.order_delivered = cls._order(terra, cls.goods | cls.service)
        cls.order_service = cls._order(casa, cls.service)
        cls.order_goods = cls._order(casa, cls.goods)
        cls.quotation = cls._order(agro, cls.goods | cls.service, confirm=False)
        cls.quotation_discounted = cls._order(terra, cls.goods | cls.service, confirm=False)
        env["sale.order.discount"].create(
            {
                "sale_order_id": cls.quotation_discounted.id,
                "discount_type": "sol_discount",
                "discount_percentage": 0.1,
            }
        ).action_apply_discount()
        cls.picking = cls.order_delivered.picking_ids
        cls.picking.move_ids.write({"quantity": 1, "picked": True})
        cls.picking.button_validate()
        env.flush_all()

    @classmethod
    def _order(cls, partner, products, confirm=True):
        order = cls.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "pricelist_id": cls.pricelist.id,
                "fiscal_position_id": False,
                "user_id": cls.env.ref("base.user_admin").id,
                "order_line": [
                    Command.create({"product_id": p.id, "product_uom_qty": 1, "tax_ids": [Command.set(cls.tax.ids)]})
                    for p in products
                ],
            }
        )
        if confirm:
            order.action_confirm()
        return order

    def _form_url(self, record):
        return f"id={record.id}&model={record._name}&view_type=form"

    def _shots(self):
        orders_action = self.env.ref("sale.action_orders").id
        to_invoice_action = self.env.ref("sale.action_orders_to_invoice").id
        return [
            {
                "url": self._form_url(self.goods),
                "name": "01_politica_facturare.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='type']", "div[name='invoice_policy']"],
            },
            {
                "url": self._form_url(self.order_waiting),
                "name": "02_comanda_marfa_nelivrata.png",
                "wait": ".o_form_view",
                "highlight": ["#create_invoice_percentage", ".o_data_row:first-child td[name='qty_delivered']"],
            },
            {
                "url": f"action={orders_action}&view_type=list",
                "name": "03_lista_comenzi.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": ["th[data-name='invoice_status']"],
            },
            {
                "url": self._form_url(self.picking),
                "name": "04_livrare_validata.png",
                "wait": ".o_form_view",
            },
            {
                "url": self._form_url(self.order_delivered),
                "name": "05_comanda_marfa_livrata.png",
                "wait": ".o_form_view",
                "highlight": ["#create_invoice", ".o_data_row:first-child td[name='qty_delivered']"],
            },
            {
                "url": f"action={to_invoice_action}&view_type=list",
                "name": "06_comenzi_de_facturat.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": ["th[data-name='invoice_status']"],
            },
            {
                "url": self._form_url(self.order_delivered),
                "name": "07_asistent_facturare.png",
                "wait": ".o_form_view",
                "eval": "document.querySelector('#create_invoice').click()",
                "eval_wait": 2500,
                "highlight": [".modal div[name='advance_payment_method']", ".modal button[name='create_invoices']"],
            },
            {
                "url": self._form_url(self.quotation),
                "name": "08_reducere_toate_liniile.png",
                "wait": ".o_form_view",
                "eval": DISCOUNT_WIZARD_JS,
                "eval_wait": 800,
                "highlight": [
                    ".modal div[name='discount_percentage']",
                    ".modal div[name='discount_type']",
                    ".modal button[name='action_apply_discount']",
                ],
            },
            {
                "url": self._form_url(self.quotation_discounted),
                "name": "09_reducere_aplicata.png",
                "wait": ".o_form_view",
                "highlight": [
                    ".o_data_row:nth-child(1) td[name='discount']",
                    ".o_data_row:nth-child(2) td[name='discount']",
                ],
            },
        ]

    def test_capture_fise(self):
        self.assertEqual(self.order_waiting.invoice_status, "no")
        self.assertEqual(self.order_delivered.invoice_status, "to invoice")
        self.assertEqual(self.order_service.invoice_status, "to invoice")
        self.assertEqual(self.order_goods.invoice_status, "no")
        self.assertEqual(self.quotation_discounted.order_line.mapped("discount"), [10.0, 10.0])
        self.capture_screenshots(self._shots())
