# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Rapoarte PDF deschise în tab nou" — generate în timpul
# testelor, în limba RO, pe compania „RO Company" în RON.
#
# Seedează o factură de client confirmată; pe ea se arată meniul de tipărire și raportul,
# apoi configurarea „Descărcare directă" pe raportul facturii.
#
# Rulare (l10n_ro e necesar doar pentru factura de exemplu, pe planul RO):
#   odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_download,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# deschide meniul ⚙ al formularului, apoi submeniul de tipărire (în Odoo 19 rapoartele
# PDF stau în submeniul „Tipăriți” al meniului ⚙)
OPEN_PRINT_MENU = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector(".o_cp_action_menus button:has(.fa-cog)").click();
    for (let t = 0; t < 10000; t += 200) {
        const sub = [...document.querySelectorAll(".o-dropdown--menu button")]
            .find((b) => b.querySelector(".fa-print"));
        if (sub) { sub.click(); break; }
        await sleep(200);
    }
    await sleep(800);
}"""
PRINT_SUBMENU = ".o-dropdown--menu button:has(.fa-print)"
OPEN_ADVANCED_TAB = """() => {
    const tab = document.querySelector("a[name='advanced']");
    if (tab) { tab.click(); }
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestDownloadScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_download"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if "account.move" not in cls.env:
            raise unittest.SkipTest("Capturile cer modulul account (factura de exemplu).")
        company = cls.prepare_ro_company()
        env = cls.env
        # factura de exemplu pe planul de conturi RO: venit din servicii (704) cu TVA 21%
        if company.chart_template != "ro":
            if "ro" not in env["account.chart.template"]._get_chart_template_mapping():
                raise unittest.SkipTest("Capturile cer modulul l10n_ro (planul de conturi RO).")
            env["account.chart.template"].try_loading("ro", company, install_demo=False)
        income = env["account.account"].search(
            [*env["account.account"]._check_company_domain(company), ("code", "=like", "704%")], limit=1
        )
        chart = env["account.chart.template"].with_company(company)
        # TVA colectat 21% pe servicii, cu denumirea tradusă pe facturile în română
        chart._load_translations(langs=["ro_RO"], companies=company)
        vat = chart.ref("tvac_21_s", raise_if_not_found=False) or env["account.tax"]
        cls.vat = vat
        cls.partner = env["res.partner"].create({"name": "Client Exemplu SRL", "city": "Cluj-Napoca"})
        cls.invoice = env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.partner.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "Servicii de consultanță",
                            "quantity": 1,
                            "price_unit": 1000.0,
                            **({"account_id": income.id} if income else {}),
                            "tax_ids": [(6, 0, vat.ids)],
                        },
                    ),
                ],
            }
        )
        cls.invoice.action_post()
        cls.report = env.ref("account.account_invoices")
        cls.report.direct_download = True
        env.flush_all()
        cls.reports_action = env.ref("base.ir_action_report")

    def _shots(self):
        return [
            # 1. Factura, cu meniul de tipărire deschis
            {
                "url": f"id={self.invoice.id}&model=account.move&view_type=form",
                "name": "01_meniu_tiparire.png",
                "wait": ".o_form_view",
                "eval": OPEN_PRINT_MENU,
                "settle": 1500,
                "highlight": [
                    PRINT_SUBMENU,
                    {
                        "ro_RO": ".o_menu_item:has-text('Factură PDF')",
                        "en_US": ".o_menu_item:has-text('Invoice PDF')",
                    },
                ],
            },
            # 2. Raportul PDF, așa cum se deschide în tabul nou
            self.report_shot("account.report_invoice_with_payments", self.invoice.id, "02_raport_tab_nou.png"),
            # 3. Lista rapoartelor, cu raportul facturii
            {
                "url": f"action={self.reports_action.id}&view_type=list",
                "name": "03_lista_rapoarte.png",
                "wait": ".o_list_view",
                "settle": 2000,
                "highlight": ["tr.o_data_row:has-text('account.report_invoice_with_payments')"],
            },
            # 4. Raportul facturii, cu Descărcare directă bifată
            {
                "url": f"action={self.reports_action.id}&id={self.report.id}&model=ir.actions.report&view_type=form",
                "name": "04_descarcare_directa.png",
                "wait": ".o_form_view",
                "eval": OPEN_ADVANCED_TAB,
                "settle": 2000,
                "highlight": ["a[name='advanced']", "label.o_form_label[for^='direct_download']"],
            },
        ]

    def _set_demo_lang(self, lang, line_name, footer):
        # factura se tipărește în limba clientului; linia și subsolul sunt text liber
        self.partner.lang = lang
        self.invoice.invoice_line_ids.with_context(check_move_validity=False).write({"name": line_name})
        self.env.company.report_footer = footer
        if self.vat:
            label = "TVA colectat 21% Servicii" if lang == "ro_RO" else "VAT collected 21% Services"
            self.vat.with_context(lang=lang).invoice_label = label
        self.env.flush_all()

    def test_capture_fise(self):
        self._set_demo_lang(
            "ro_RO", "Servicii de consultanță", "Document generat pentru documentație — date de exemplu."
        )
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self._set_demo_lang("en_US", "Consulting services", "Document generated for documentation — sample data.")
        self.capture_screenshots(self._shots(), lang="en_US")
