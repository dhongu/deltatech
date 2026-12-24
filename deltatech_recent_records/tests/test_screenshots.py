# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Istoric recent”: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (en/demo.gif).
#
# Modulul depinde doar de `web`; capturile arată un istoric amestecat (comenzi, oportunități, sarcini,
# contacte), deci testul rulează doar dacă sunt instalate Vânzări, CRM și Proiect. Toate înregistrările
# sunt fictive și create în tranzacția testului.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i sale_management,crm,project,deltatech_recent_records,deltatech_doc_screenshots \
#       --test-tags=/deltatech_recent_records:TestRecentRecordsScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest
from datetime import timedelta

from odoo import fields
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

HELPERS = """const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const until = async (sel) => {
        for (let i = 0; i < 60 && !document.querySelector(sel); i++) {
            await sleep(100);
        }
    };
    const row = (name) => [...document.querySelectorAll(".o_recent_record")].find(
        (el) => el.querySelector(".o_recent_record_name").textContent === name
    );
    const openMenu = async () => {
        // formularul intră în istoric după 0,7 secunde
        await sleep(1200);
        document.querySelector(".o_recent_records_toggler").click();
        await until(".o_recent_record");
        await sleep(500);
    };
    const openPalette = async () => {
        await sleep(1200);
        document.body.dispatchEvent(
            new KeyboardEvent("keydown", {key: "k", ctrlKey: true, bubbles: true})
        );
        await until(".o_recent_command");
        await sleep(500);
    };"""


def script(body):
    return "async () => {\n    " + HELPERS + "\n    " + body + "\n}"


# contur fără bulină numerotată: bulina ar acoperi iconița activităților, tot un ceas
OUTLINE_BUTTON = script(
    """const button = document.querySelector(".o_recent_records_toggler");
    button.style.outline = "3px solid #f08020";
    button.style.outlineOffset = "-3px";
    button.style.borderRadius = "6px";"""
)
OPEN_MENU = script("await openMenu();")
PIN_TWO = script(
    """await openMenu();
    for (const name of ["Migrare CRM", "Contract cadru 2027"]) {
        row(name).querySelector(".o_recent_record_pin").click();
        await sleep(900);
    }"""
)
OPEN_PALETTE = script("await openPalette();")
SEARCH_PALETTE = script(
    """await openPalette();
    const input = document.querySelector(".o_command_palette_search input");
    input.value = "raft";
    input.dispatchEvent(new InputEvent("input", {bubbles: true}));
    await sleep(1500);"""
)
CLEAR = script(
    """await openMenu();
    document.querySelector(".o_recent_records_clear").click();
    await sleep(900);"""
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestRecentRecordsScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_recent_records"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if any(model not in cls.env for model in ("sale.order", "crm.lead", "project.task")):
            raise unittest.SkipTest("capturile cer Vânzări, CRM și Proiect instalate")
        cls.prepare_ro_company(name="Demo Distribuție SRL")
        cls._seed()

    @classmethod
    def _seed(cls):
        env = cls.env
        env["product.pricelist"].search([]).currency_id = env.company.currency_id
        # cota standard din România; baza fără plan de conturi RO vine cu 15%
        for tax in env.company.account_sale_tax_id | env.company.account_purchase_tax_id:
            if tax.amount == 21:
                continue
            tax.amount = 21
            for lang, label in (("en_US", "VAT 21%"), ("ro_RO", "TVA 21%")):
                tax.with_context(lang=lang).name = "21%"
                tax.tax_group_id.with_context(lang=lang).name = label
        Partner = env["res.partner"]
        alfa = Partner.create({"name": "Alfa Logistic SRL", "is_company": True, "city": "Cluj-Napoca"})
        beta = Partner.create({"name": "Beta Construct SRL", "is_company": True, "city": "Brașov"})
        ana = Partner.create({"name": "Ana Popescu", "email": "ana@example.com"})
        product = env["product.product"].create({"name": "Raft metalic 2 m", "list_price": 450, "type": "consu"})

        def order(partner, name, qty):
            return env["sale.order"].create(
                {
                    "partner_id": partner.id,
                    "name": name,
                    "order_line": [(0, 0, {"product_id": product.id, "product_uom_qty": qty})],
                }
            )

        def lead(name, partner):
            return env["crm.lead"].create({"name": name, "type": "opportunity", "partner_id": partner.id})

        project = env["project.project"].create({"name": "Implementare ERP"})

        def task(name):
            return env["project.task"].create({"name": name, "project_id": project.id})

        cls.order = order(alfa, "SO/2026/0148", 12)
        day = 24 * 60
        # (înregistrarea, cu câte minute în urmă a fost deschisă)
        history = [
            (ana, 6),
            (order(beta, "SO/2026/0147", 4), 14),
            (lead("Etichete raft", beta), 27),
            (task("Pregătire inventar"), 48),
            (lead("Migrare CRM", alfa), day + 40),
            (project, day + 95),
            (product.product_tmpl_id, day + 150),
            (task("Contract cadru 2027"), 3 * day),
            (beta, 4 * day),
            (order(alfa, "SO/2026/0139", 8), 6 * day),
        ]
        admin = env.ref("base.user_admin")
        now = fields.Datetime.now()
        Recent = env["deltatech.recent.record"]
        Recent.search([("user_id", "=", admin.id)]).unlink()
        Recent.create(
            [
                {
                    "user_id": admin.id,
                    "res_model": record._name,
                    "res_id": record.id,
                    "last_visit": now - timedelta(minutes=minutes),
                }
                for record, minutes in history
            ]
        )
        cls.action = env.ref("sale.action_quotations_with_onboarding")
        cls.menu = env.ref("sale.sale_menu_root")
        env.flush_all()

    def _url(self):
        return f"action={self.action.id}&menu_id={self.menu.id}&id={self.order.id}&model=sale.order&view_type=form"

    def _shots(self):
        """Pașii se continuă unul pe altul: fixările de la 03 se văd și la 06."""
        common = {"url": self._url(), "wait": ".o_form_view .o_field_widget"}
        return [
            {**common, "name": "01_buton_istoric.png", "eval": OUTLINE_BUTTON},
            {**common, "name": "02_lista_istoric.png", "eval": OPEN_MENU},
            {
                **common,
                "name": "03_fixare.png",
                "eval": PIN_TWO,
                "highlight": ".o_recent_section_pinned",
            },
            {**common, "name": "04_ctrl_k_propuneri.png", "eval": OPEN_PALETTE},
            {**common, "name": "05_ctrl_k_cautare.png", "eval": SEARCH_PALETTE},
            {**common, "name": "06_istoric_golit.png", "eval": CLEAR, "highlight": ".o_recent_records_header"},
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1500, 860))

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US", viewport=(1500, 860))

    def test_capture_banner(self):
        """Captura bannerului Apps Store, la proporția ferestrei din banner (vezi banner.json)."""
        self.capture_screenshots(
            [
                {
                    "url": self._url(),
                    "name": "banner_history.png",
                    "wait": ".o_form_view .o_field_widget",
                    "eval": PIN_TWO,
                }
            ],
            lang="en_US",
            viewport=(980, 705),
        )

    def _gif_steps(self):
        def row(name):
            return f".o_recent_record:has(.o_recent_record_name:text-is('{name}'))"

        toggler = ".o_recent_records_toggler"
        return [
            {"goto": self._url(), "wait": ".o_form_view .o_field_widget", "hold": 1500},
            {"caption": "Which record did I have open a moment ago?", "hold": 2000},
            {"caption": "The history button knows", "click": toggler, "wait_after": ".o_recent_record", "hold": 2400},
            {"caption": "One click takes you back", "click": row("Ana Popescu"), "hold": 2600},
            {
                "caption": "Pin the records you need all week",
                "click": toggler,
                "wait_after": ".o_recent_record",
                "hold": 800,
            },
            {
                "click": row("Migrare CRM") + " .o_recent_record_pin",
                "wait_after": ".o_recent_section_pinned",
                "hold": 2200,
            },
            {"press": "Escape", "hold": 400},
            {"caption": "Or press Ctrl+K and type a few letters", "press": "Control+k", "hold": 1800},
            {"type": "raft", "into": ".o_command_palette_search input", "hold": 1800},
            {"press": "Enter", "hold": 2600},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # butonul modulului stă în bara de sus, deci bara de iconuri rămâne vizibilă
        self.capture_gif(self._gif_steps(), lang="en_US", hide_systray=False)
