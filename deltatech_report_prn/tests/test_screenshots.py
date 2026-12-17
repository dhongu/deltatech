# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa modulului, în limba RO. Modulul nu are un raport PRN propriu:
# testul creează o etichetă ZPL de exemplu pe contacte (modelul există fără alte aplicații).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i contacts,l10n_ro,deltatech_report_prn,deltatech_doc_screenshots \
#       --test-tags=/deltatech_report_prn:TestReportPrnScreenshots --stop-after-init
import unittest
from html import escape

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

ZPL_ARCH = """<t t-name="deltatech_report_prn.demo_address_label"><t t-foreach="docs" t-as="o">^XA
^CI28
^FO30,30^A0N,40,40^FD<t t-out="o.name"/>^FS
^FO30,90^A0N,28,28^FD<t t-out="o.street"/>^FS
^FO30,130^A0N,28,28^FD<t t-out="o.zip"/> <t t-out="o.city"/>^FS
^FO30,180^BY2^BCN,80,Y,N,N^FD<t t-out="o.ref"/>^FS
^XZ
</t></t>"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestReportPrnScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_report_prn"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Etichete SRL")
        env = cls.env
        env["ir.ui.view"].create(
            {
                "name": "Etichetă adresă (ZPL)",
                "type": "qweb",
                "key": "deltatech_report_prn.demo_address_label",
                "arch_db": ZPL_ARCH,
            }
        )
        cls.report = env["ir.actions.report"].create(
            {
                "name": "Etichetă adresă Zebra",
                "model": "res.partner",
                "report_name": "deltatech_report_prn.demo_address_label",
                "report_type": "qweb-prn",
                "print_report_name": "'Eticheta-' + object.ref",
            }
        )
        cls.report.create_action()
        cls.partner = env["res.partner"].create(
            {
                "name": "Ferma Verde SRL",
                "is_company": True,
                "ref": "CL00125",
                "street": "Str. Câmpului nr. 12",
                "zip": "400001",
                "city": "Cluj-Napoca",
                "country_id": env.ref("base.ro").id,
            }
        )
        env.flush_all()

    def _file_html(self):
        """Fișierul .prn descărcat, așa cum îl arată un editor de text."""
        content, _type = self.env["ir.actions.report"]._render_qweb_prn(self.report.report_name, self.partner.ids)
        text = content.decode() if isinstance(content, bytes) else str(content)
        self.assertTrue(text.startswith("^XA"))
        return (
            "<html><body style='margin:24px;font-family:sans-serif;background:#fff'>"
            f"<div style='display:inline-block;border:1px solid #bbb;border-radius:6px'>"
            f"<div style='background:#eee;padding:8px 16px;font-weight:bold'>Eticheta-{self.partner.ref}.prn</div>"
            f"<pre style='margin:0;padding:16px;font-size:16px;line-height:1.5'>{escape(text)}</pre></div></body></html>"
        )

    def test_capture_fise(self):
        contacts = self.env.ref("base.action_partner_form").id
        reports = self.env.ref("base.ir_action_report").id
        self.capture_screenshots(
            [
                {
                    "url": f"action={reports}&id={self.report.id}&model=ir.actions.report&view_type=form",
                    "name": "01_raport_prn.png",
                    "wait": ".o_form_view",
                    "click_tab": "Setări",
                    "highlight": ["div[name='report_type']", "div[name='print_report_name']"],
                    "settle": 2000,
                },
                {
                    "url": f"action={contacts}&id={self.partner.id}&model=res.partner&view_type=form",
                    "name": "02_meniu_tiparire.png",
                    "wait": ".o_form_view",
                    "click_btn": ".o_cp_action_menus button",
                    "wait_after": ".o-dropdown--menu",
                    "highlight": [".o-dropdown--menu .o-dropdown-item:has-text('Etichetă adresă Zebra')"],
                },
                {"html": self._file_html(), "name": "03_fisier_prn.png"},
            ],
            viewport=(1500, 900),
        )
