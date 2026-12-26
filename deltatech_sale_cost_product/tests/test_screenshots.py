# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Costul mărfurilor pe comanda de vânzare", în limba RO, pe
# compania „Demo Cost SRL" în RON: o ofertă și trei comenzi confirmate, cu două produse
# (cost 60 lei și 25 lei).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_sale_cost_product,l10n_ro,l10n_ro_doc_screenshots \
#       --test-tags=/deltatech_sale_cost_product:TestSaleCostProductScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Selectează comenzile și deschide meniul „Acțiuni", cu intrarea de recalculare marcată.
JS_OPEN_ACTIONS = """
async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('thead .o_list_record_selector input').click();
    await sleep(1000);
    [...document.querySelectorAll('.o_control_panel button')]
        .find((b) => /Acțiuni|Actions/.test(b.textContent))
        .click();
    await sleep(1000);
    const item = [...document.querySelectorAll('.o-dropdown-item')]
        .find((e) => /Calculează costul mărfurilor|Calculate Cost of Goods/.test(e.textContent));
    item.id = 'calculate_cost_of_goods';
}
"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleCostProductScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_sale_cost_product"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("l10n_ro_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Cost SRL")
        env = cls.env
        company = env.company
        groups = env.ref("sales_team.group_sale_manager") | env.ref(
            "deltatech_sale_cost_product.group_view_cost_on_sale"
        )
        env.user.group_ids |= groups
        # admin este cel autentificat în browserul de capturi
        env.ref("base.user_admin").write(
            {
                "company_ids": [Command.link(company.id)],
                "company_id": company.id,
                "group_ids": [Command.link(group.id) for group in groups],
            }
        )

        partner = env["res.partner"].create({"name": "Client Demo SRL", "country_id": env.ref("base.ro").id})
        products = env["product.product"].create(
            [
                {"name": "Lampă de birou demo", "type": "consu", "standard_price": 60.0, "list_price": 100.0},
                {"name": "Bec LED demo", "type": "consu", "standard_price": 25.0, "list_price": 40.0},
            ]
        )

        def order(quantities):
            return env["sale.order"].create(
                {
                    "partner_id": partner.id,
                    "order_line": [
                        Command.create({"product_id": product.id, "product_uom_qty": quantity})
                        for product, quantity in zip(products, quantities, strict=True)
                    ],
                }
            )

        cls.quotation = order((2, 4))
        for quantities in ((1, 2), (3, 5), (10, 20)):
            order(quantities).action_confirm()
        cls.act_orders = env.ref("sale.action_orders")

    def test_capture_fise(self):
        self.capture_screenshots(
            [
                # 1. Oferta, înainte de confirmare
                {
                    "url": f"id={self.quotation.id}&model=sale.order&view_type=form",
                    "name": "01_confirmare_oferta.png",
                    "wait": ".o_form_view",
                    # prima pagină compilează resursele web
                    "timeout": 90000,
                    "settle": 3000,
                    "highlight": ["button[name='action_confirm']"],
                },
                # 2. Coloana și totalul ei, în lista deschisă din meniul Comenzi
                {
                    "url": f"action={self.act_orders.id}&view_type=list",
                    "name": "02_lista_costul_marfurilor.png",
                    "wait": ".o_list_view",
                    "settle": 2500,
                    "highlight": ["th[data-name='cost_of_goods']"],
                },
                # 3. Acțiunea de recalculare
                {
                    "url": f"action={self.act_orders.id}&view_type=list",
                    "name": "03_actiune_recalculare.png",
                    "wait": ".o_list_view",
                    "settle": 2500,
                    "eval": JS_OPEN_ACTIONS,
                    "eval_wait": 800,
                    "highlight": ["#calculate_cost_of_goods"],
                },
            ]
        )
