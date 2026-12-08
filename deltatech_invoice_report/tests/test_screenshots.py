# ©  2026 Terrabit
# License OPL-1 (https://www.odoo.com/documentation/user/legal/licenses.html#odoo-apps).
#
# Capturi de ecran pentru fișa „Istoricul facturat pe produs și analiza pe județ și furnizor" —
# generate în timpul testelor, pe compania „Demo Agro SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN).
#
# Seedează un produs cu furnizor implicit, facturi de achiziție și de vânzare pe trei ani către
# clienți din trei județe (plus o notă de credit), apoi reconstruiește istoricul ca acțiunea
# programată.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_invoice_report,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_invoice_report:TestInvoiceReportScreenshots \
#       --stop-after-init --http-port=8987 --gevent-port=8988
import json
import unittest
from datetime import date

from odoo import Command, fields
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


def _group_by_js(customers, option=None, custom_field=None):
    """Lasă doar facturile clienților și înlocuiește gruparea implicită pe luni.

    ``customers`` e eticheta filtrului „Clienți" în limba capturii; ``option`` o opțiune din
    Grupează după, ``custom_field`` un câmp ales din Grup personalizat.
    """
    return f"""async () => {{
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (const facet of document.querySelectorAll('.o_searchview_facet')) {{
        if (facet.querySelector('.oi-group')) {{
            facet.querySelector('.o_facet_remove').click();
            await sleep(800);
        }}
    }}
    document.querySelector('.o_searchview_dropdown_toggler').click();
    await sleep(800);
    const pick = (selector, text) => {{
        const el = [...document.querySelectorAll(selector)].find((e) => e.textContent.trim() === text);
        if (el) el.click();
        return el;
    }};
    const facetsText = [...document.querySelectorAll('.o_searchview_facet')].map((f) => f.textContent).join(' ');
    if (!facetsText.includes({json.dumps(customers)})) {{
        pick('.o_filter_menu .o_menu_item, .o_filter_menu .dropdown-item', {json.dumps(customers)});
        await sleep(800);
    }}
    const option = {json.dumps(option)};
    const customField = {json.dumps(custom_field)};
    if (option) {{
        pick('.o_group_by_menu .o_menu_item, .o_group_by_menu .dropdown-item', option);
    }}
    if (customField) {{
        const select = document.querySelector('.o_add_custom_group_menu');
        if (select) {{
            select.value = customField;
            select.dispatchEvent(new Event('change', {{ bubbles: true }}));
        }}
    }}
    await sleep(1200);
    document.querySelector('.o_searchview_dropdown_toggler').click();
    await sleep(1200);
}}"""


# Analiza deschisă din butonul produsului pornește pe grafic: trecem pe pivot (ani × tip document).
SWITCH_TO_PIVOT = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const pivot = document.querySelector('.o_switch_view.o_pivot');
    if (pivot) pivot.click();
    await sleep(2000);
}"""


# Tab-ul Istoric, pe textul englez al tab-ului (GIF-ul e în engleză).
OPEN_HISTORY_TAB = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const tab = [...document.querySelectorAll('.o_notebook .nav-link')].find((el) => el.textContent.trim() === 'History');
    if (tab) tab.click();
    await sleep(1500);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestInvoiceReportScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_invoice_report"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Agro SRL")
        env = cls.env
        env["res.lang"]._activate_lang("en_US")  # capturile EN și GIF-ul
        if company.chart_template != "ro" and not env["account.move"].search_count([("company_id", "=", company.id)]):
            env["account.chart.template"].try_loading("ro", company, install_demo=False)
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        admin.group_ids = [Command.link(env.ref("account.group_account_manager").id)]
        romania = env.ref("base.ro")

        def partner(name, city, state_xmlid):
            return env["res.partner"].create(
                {
                    "name": name,
                    "is_company": True,
                    "city": city,
                    "country_id": romania.id,
                    "state_id": env.ref(state_xmlid).id,
                }
            )

        supplier = partner("Agro Furnizor SRL", "Arad", "base.RO_AR")
        other_supplier = partner("Semințe Vest SRL", "Timișoara", "base.RO_TM")
        customers = {
            "cj": partner("Ferma Verde SRL", "Cluj-Napoca", "base.RO_CJ"),
            "is": partner("Agro Moldova SRL", "Iași", "base.RO_IS"),
            "tm": partner("Câmpia Banatului SRL", "Timișoara", "base.RO_TM"),
        }

        def product(name, code, price, cost, vendor, category):
            return env["product.template"].create(
                {
                    "name": name,
                    "categ_id": env["product.category"].create({"name": category}).id,
                    "default_code": code,
                    "type": "consu",
                    "list_price": price,
                    "standard_price": cost,
                    "seller_ids": [Command.create({"partner_id": vendor.id, "price": cost})],
                }
            )

        cls.npk = product("Îngrășământ NPK 15-15-15, sac 50 kg", "NPK50", 180.0, 140.0, supplier, "Îngrășăminte")
        seed = product("Sămânță porumb hibrid, sac 25 kg", "PRB25", 650.0, 520.0, other_supplier, "Semințe")
        npk = cls.npk.product_variant_id
        seed = seed.product_variant_id

        def move(move_type, part, day, lines):
            invoice = env["account.move"].create(
                {
                    "move_type": move_type,
                    "partner_id": part.id,
                    "invoice_date": day,
                    "date": day,
                    "invoice_line_ids": [
                        Command.create({"product_id": prod.id, "quantity": qty, "price_unit": price})
                        for prod, qty, price in lines
                    ],
                }
            )
            invoice.action_post()
            return invoice

        year = fields.Date.today().year
        y2, y1 = year - 2, year - 1
        # achiziții: NPK de la Agro Furnizor, porumb de la Semințe Vest
        move("in_invoice", supplier, date(y2, 3, 10), [(npk, 400, 138.0)])
        move("in_invoice", supplier, date(y1, 2, 20), [(npk, 500, 140.0)])
        move("in_invoice", supplier, date(year, 2, 18), [(npk, 600, 142.0)])
        move("in_refund", supplier, date(year, 3, 5), [(npk, 20, 142.0)])  # saci deteriorați, returnați
        move("in_invoice", other_supplier, date(y1, 3, 1), [(seed, 200, 515.0)])
        move("in_invoice", other_supplier, date(year, 3, 2), [(seed, 250, 520.0)])
        # vânzări pe trei județe
        move("out_invoice", customers["cj"], date(y2, 4, 15), [(npk, 220, 175.0)])
        move("out_invoice", customers["is"], date(y2, 5, 6), [(npk, 130, 175.0)])
        move("out_invoice", customers["cj"], date(y1, 4, 8), [(npk, 260, 178.0), (seed, 60, 640.0)])
        move("out_invoice", customers["is"], date(y1, 4, 22), [(npk, 150, 178.0)])
        move("out_invoice", customers["tm"], date(y1, 5, 12), [(npk, 70, 178.0), (seed, 90, 640.0)])
        move("out_invoice", customers["cj"], date(year, 4, 3), [(npk, 300, 180.0), (seed, 80, 650.0)])
        move("out_invoice", customers["tm"], date(year, 4, 20), [(npk, 180, 180.0), (seed, 110, 650.0)])
        move("out_invoice", customers["is"], date(year, 5, 9), [(npk, 120, 180.0)])
        move("out_refund", customers["is"], date(year, 5, 16), [(npk, 10, 180.0)])  # retur client
        # ca după rularea acțiunii programate
        env["product.template"]._cron_invoice_history()
        env.flush_all()

    def _product_url(self):
        action = self.env.ref("account.product_product_action_sellable")
        menu = self.env.ref("account.product_product_menu_sellable")
        return f"action={action.id}&menu_id={menu.id}&model=product.template&view_type=form&id={self.npk.id}"

    def _analysis_url(self, view_type="pivot"):
        action = self.env.ref("account.action_account_invoice_report_all")
        menu = self.env.ref("account.menu_action_account_invoice_report_all")
        return f"action={action.id}&menu_id={menu.id}&model=account.invoice.report&view_type={view_type}"

    def _cron_url(self):
        cron = self.env.ref("deltatech_invoice_report.ir_cron_update_product_invoice_history_by_year")
        action = self.env.ref("base.ir_cron_act")
        return f"action={action.id}&model=ir.cron&view_type=form&id={cron.id}"

    def _shots(self):
        return [
            {
                "url": self._product_url(),
                "name": "01_produs_istoric.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Istoric", "en_US": "History"},
                "settle": 2000,
                "highlight": [
                    "button[name='action_view_invoice']",
                    "button[name='refresh_invoice_history']",
                    ".o_invoice_history_computed",
                ],
            },
            {
                "url": self._product_url(),
                "name": "02_analiza_produs.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_view_invoice']",
                "wait_after": ".o_graph_renderer, .o_pivot",
                "eval": SWITCH_TO_PIVOT,
                "settle": 2000,
            },
            {
                "url": self._analysis_url(),
                "name": "03_analiza_judet.png",
                "wait": ".o_pivot",
                "eval": {
                    "ro_RO": _group_by_js("Clienți", option="Județ"),
                    "en_US": _group_by_js("Customers", option="Region"),
                },
                "settle": 2000,
            },
            {
                "url": self._analysis_url(),
                "name": "04_analiza_furnizor.png",
                "wait": ".o_pivot",
                "eval": {
                    "ro_RO": _group_by_js("Clienți", custom_field="supplier_id"),
                    "en_US": _group_by_js("Customers", custom_field="supplier_id"),
                },
                "settle": 2000,
            },
            {
                "url": self._cron_url(),
                "name": "05_actiune_programata.png",
                "wait": ".o_form_view",
                "settle": 1500,
                "highlight": ["button[name='method_direct_trigger']"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._product_url(), "wait": ".o_form_view", "timeout": 60000},
            {"eval": OPEN_HISTORY_TAB},
            {
                "caption": "Yearly quantities bought and sold, on the product",
                "move": "div[name='invoice_history']",
                "hold": 2600,
            },
            {
                "caption": "One click opens the invoice analysis",
                "move": "button[name='action_view_invoice']",
                "hold": 1600,
            },
            {"click": "button[name='action_view_invoice']", "wait_after": ".o_graph_renderer, .o_pivot"},
            {"eval": SWITCH_TO_PIVOT},
            {"caption": "Sales by year and document type", "move": ".o_pivot table", "hold": 2600},
            {"goto": self._analysis_url(), "wait": ".o_pivot"},
            {"eval": _group_by_js("Customers", option="Region")},
            {"caption": "Invoice analysis grouped by region", "move": ".o_pivot table", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
