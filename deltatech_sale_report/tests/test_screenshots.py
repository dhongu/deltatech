# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „E-mailul clientului în analiza vânzărilor" — generate în timpul
# testelor, în limba RO (fișa) și EN (readme/USAGE.md).
#
# Fluxul: managerul de vânzări deschide analiza vânzărilor (pivot) și o grupează după
# „E-mail partener"; agentul de vânzări deschide aceeași analiză și câmpul nu apare în grupare.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_sale_report,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_report:TestSaleReportScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# deschide meniul „Caută" și extinde lista „Adăugați grupare personalizată" (după valoarea
# tehnică, valabil în orice limbă); cu ``pick`` alege și câmpul respectiv
OPEN_CUSTOM_GROUP_JS = """async () => {
    const pick = __PICK__;
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    document.querySelector(".o_searchview_dropdown_toggler").click();
    await sleep(800);
    const select = document.querySelector("select.o_add_custom_group_menu");
    if (pick) {
        select.value = "partner_email";
        select.dispatchEvent(new Event("change", {bubbles: true}));
        await sleep(2500);
        document.querySelector(".o_searchview_dropdown_toggler").click();
        await sleep(800);
    } else {
        select.size = 17;
    }
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestSaleReportScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_report"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company()
        group_user = cls.env.ref("base.group_user")
        cls.agent = cls.env["res.users"].create(
            {
                "name": "Andrei Agent",
                "login": "agent_vanzari",
                "password": "agent_vanzari",
                "email": "agent@example.com",
                "group_ids": [Command.set([group_user.id, cls.env.ref("sales_team.group_sale_salesman").id])],
            }
        )
        product = cls.env["product.product"].create({"name": "Bormașină electrică", "type": "consu", "list_price": 450})
        clients = [
            ("Ferma Verde SRL", "achizitii@fermaverde.example.com"),
            ("Constructii Delta SRL", "comenzi@constructiidelta.example.com"),
            ("Atelier Mecanic SRL", "office@atelier.example.com"),
        ]
        for index, (name, email) in enumerate(clients, start=1):
            partner = cls.env["res.partner"].create({"name": name, "email": email})
            order = cls.env["sale.order"].create(
                {
                    "partner_id": partner.id,
                    "user_id": cls.agent.id,
                    "order_line": [Command.create({"product_id": product.id, "product_uom_qty": 2 * index})],
                }
            )
            order.action_confirm()

    def _url(self, with_menu=True):
        action = self.env.ref("sale.action_order_report_all")
        menu = f"&menu_id={self.env.ref('sale.menu_reporting_sales').id}" if with_menu else ""
        return f"action={action.id}{menu}&model=sale.report&view_type=pivot"

    def _shots_manager(self):
        wait = ".o_pivot, .o_pivot_view"
        return [
            {"url": self._url(), "name": "01_analiza_vanzari.png", "wait": wait, "settle": 2500},
            {
                "url": self._url(),
                "name": "02_grupare_email.png",
                "wait": wait,
                "eval": OPEN_CUSTOM_GROUP_JS.replace("__PICK__", "true"),
                "eval_wait": 1500,
                "settle": 2500,
            },
        ]

    def _shots_agent(self):
        return [
            {
                "url": self._url(with_menu=False),
                "name": "03_agent_fara_email.png",
                "wait": ".o_pivot, .o_pivot_view",
                "eval": OPEN_CUSTOM_GROUP_JS.replace("__PICK__", "false"),
                "eval_wait": 1500,
                "settle": 2500,
            }
        ]

    def _capture(self, lang=None):
        kwargs = {"lang": lang} if lang else {}
        self.capture_screenshots(self._shots_manager(), **kwargs)
        self.capture_screenshots(self._shots_agent(), login="agent_vanzari", **kwargs)

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")
