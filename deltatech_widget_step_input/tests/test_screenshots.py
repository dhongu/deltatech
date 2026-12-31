# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Câmp numeric cu butoane − / +" (RO) și, din aceleași shot-uri,
# pentru readme/USAGE.md (EN), plus GIF-ul demo (EN).
#
# Modulul nu schimbă niciun view standard. Demonstrația se face aici, doar în test: widget-ul
# se pune prin view-uri moștenite pe Secvențe (Setări › Tehnic › Interfață utilizator › Secvențe & Identificatori › Secvențe,
# mod dezvoltator),
# pe câmpurile întregi Mărime secvență (padding, 0–10) și Pas (number_increment, minim 1), iar lista
# de secvențe devine editabilă. View-urile și secvența demo se creează în tranzacția testului.
#
# Rulare:
#   .venv/bin/python odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_widget_step_input \
#       --test-tags=/deltatech_widget_step_input:TestStepInputScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    try:
        from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
    except ImportError:
        ScreenshotCase = None

FORM_ARCH = """
<data>
    <field name="padding" position="attributes">
        <attribute name="widget">step_input</attribute>
        <attribute name="options">{'min': 0, 'max': 10}</attribute>
    </field>
    <field name="number_increment" position="attributes">
        <attribute name="widget">step_input</attribute>
        <attribute name="options">{'min': 1}</attribute>
    </field>
</data>
"""

LIST_ARCH = """
<data>
    <xpath expr="/list" position="attributes">
        <attribute name="editable">bottom</attribute>
    </xpath>
    <field name="padding" position="attributes">
        <attribute name="widget">step_input</attribute>
        <attribute name="options">{'min': 0, 'max': 10}</attribute>
    </field>
</data>
"""

PADDING = ".o_field_widget[name='padding']"
PLUS = f"{PADDING} .o_step_input_increase"
MINUS = f"{PADDING} .o_step_input_decrease"
INPUT = f"{PADDING} input"
INCREMENT = ".o_field_widget[name='number_increment']"
FORM_READY = f"{PADDING} .o_step_input"

JS_HELPERS = """
// Numele bazei de test din meniul utilizatorului nu are ce căuta în manual.
if (!document.getElementById('step_input_shots_css')) {
    const style = document.createElement('style');
    style.id = 'step_input_shots_css';
    style.textContent = '.oe_topbar_name mark { display: none !important; }';
    document.head.appendChild(style);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const waitFor = async (sel, timeout = 10000) => {
    const start = Date.now();
    while (Date.now() - start < timeout) {
        const el = document.querySelector(sel);
        if (el) { return el; }
        await sleep(100);
    }
    throw new Error('timeout: ' + sel);
};
const tap = async (sel, times = 1) => {
    for (let i = 0; i < times; i++) {
        const el = await waitFor(sel);
        el.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, button: 0}));
        el.dispatchEvent(new PointerEvent('pointerup', {bubbles: true, button: 0}));
        window.dispatchEvent(new PointerEvent('pointerup', {bubbles: true, button: 0}));
        await sleep(250);
    }
};
const focusIn = async (sel) => {
    const input = await waitFor(sel);
    input.focus();
    // Cursorul la final, fără textul selectat la focus.
    input.setSelectionRange(input.value.length, input.value.length);
    await sleep(300);
};
const type = async (sel, value) => {
    const input = await waitFor(sel);
    input.focus();
    input.value = value;
    input.dispatchEvent(new Event('input', {bubbles: true}));
    input.dispatchEvent(new Event('change', {bubbles: true}));
    input.blur();
    await sleep(500);
};
"""


def scenario(body):
    """Scenariu JS asincron rulat în pagină înainte de captură."""
    return "(async () => {" + JS_HELPERS + body + "})()"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestStepInputScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_widget_step_input"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots / l10n_ro_doc_screenshots indisponibil")
        super().setUpClass()
        cls.activate_ro_lang()
        cls.force_light_theme()
        View = cls.env["ir.ui.view"]
        View.create(
            {
                "name": "ir.sequence.form.step_input.demo",
                "model": "ir.sequence",
                "inherit_id": cls.env.ref("base.sequence_view").id,
                "arch": FORM_ARCH,
            }
        )
        View.create(
            {
                "name": "ir.sequence.list.step_input.demo",
                "model": "ir.sequence",
                "inherit_id": cls.env.ref("base.sequence_view_tree").id,
                "arch": LIST_ARCH,
            }
        )
        cls.sequence = cls.env["ir.sequence"].create(
            {
                "name": "Comenzi tabletă",
                "code": "step.input.demo",
                "prefix": "TAB/",
                "padding": 4,
                "number_increment": 1,
            }
        )
        # Formularul se salvează la navigare: lista și mobilul au secvențele lor.
        cls.sequence_typed = cls.env["ir.sequence"].create(
            {"name": "Comenzi depozit", "code": "step.input.typed", "prefix": "DEP/", "padding": 4}
        )
        cls.sequence_list = cls.env["ir.sequence"].create(
            {"name": "Livrări telefon", "code": "step.input.list", "prefix": "TEL/", "padding": 3}
        )
        cls.sequence_mobile = cls.env["ir.sequence"].create(
            {"name": "Inventar mobil", "code": "step.input.mobile", "prefix": "INV/", "padding": 5}
        )
        cls.form_path = f"/odoo/action-base.ir_sequence_form/{cls.sequence.id}?debug=1"
        cls.typed_path = f"/odoo/action-base.ir_sequence_form/{cls.sequence_typed.id}?debug=1"
        cls.mobile_path = f"/odoo/action-base.ir_sequence_form/{cls.sequence_mobile.id}?debug=1"
        cls.list_path = "/odoo/action-base.ir_sequence_form?debug=1"

    def _shots(self):
        return [
            {
                "path": self.form_path,
                "name": "01_formular_butoane.png",
                "wait": FORM_READY,
                "eval": scenario(f'await focusIn("{INPUT}");'),
                "eval_wait": 500,
                "highlight": [PADDING],
            },
            {
                "path": self.form_path,
                "name": "02_plus_apasat.png",
                "wait": FORM_READY,
                "eval": scenario(f'await tap("{PLUS}", 2); await focusIn("{INPUT}");'),
                "eval_wait": 800,
                "highlight": [PADDING],
            },
            {
                "path": self.form_path,
                "name": "03_limita_maxima.png",
                "wait": FORM_READY,
                "eval": scenario(
                    f'await tap("{PLUS}", 6); await waitFor("{PLUS}:disabled"); await focusIn("{INPUT}");'
                ),
                "eval_wait": 800,
                "highlight": [PADDING],
            },
            {
                "path": self.typed_path,
                "name": "04_valoare_tastata.png",
                "wait": FORM_READY,
                "eval": scenario(
                    f'await type("{INPUT}", "25"); await waitFor("{PLUS}:disabled"); await focusIn("{INPUT}");'
                ),
                "eval_wait": 800,
                "highlight": [PADDING],
            },
            {
                "path": self.list_path,
                "name": "05_lista_editabila.png",
                "wait": ".o_list_view",
                "eval": scenario(
                    """
                    const cell = [...document.querySelectorAll('.o_data_row')].find(
                        (r) => /Livrări telefon|Phone deliveries/.test(r.textContent)
                    ).querySelector(".o_data_cell[name='padding']");
                    cell.click();
                    await waitFor(".o_selected_row .o_step_input");
                    await tap(".o_selected_row .o_step_input_increase");
                    await focusIn(".o_selected_row .o_step_input_value");
                    """
                ),
                "eval_wait": 800,
                "highlight": [".o_selected_row .o_data_cell[name='padding']"],
            },
        ]

    def _mobile_shots(self):
        return [
            {
                "path": self.mobile_path,
                "name": "06_mobil_formular.png",
                "wait": f"{PADDING} .o_step_input_large",
                "eval": scenario(f'await focusIn("{INPUT}");'),
                "eval_wait": 500,
                "highlight": [PLUS],
            },
        ]

    def _capture(self, lang="ro_RO"):
        self.capture_screenshots(self._shots(), lang=lang)
        self.capture_screenshots(self._mobile_shots(), viewport=(390, 844), lang=lang)

    def test_capture_fise(self):
        # Capturile fișei sunt în română, inclusiv numele companiei.
        self.env.company.name = "Compania Mea SRL"
        self._capture()

    def _english_names(self):
        """Date în engleză pe capturile EN (USAGE.md, Apps Store)."""
        names = {
            self.sequence: "Tablet orders",
            self.sequence_typed: "Warehouse orders",
            self.sequence_list: "Phone deliveries",
            self.sequence_mobile: "Mobile inventory",
        }
        for sequence, name in names.items():
            sequence.name = name

    def test_capture_usage(self):
        self._english_names()
        self._capture(lang="en_US")

    def _gif_steps(self):
        return [
            {"path": self.form_path, "wait": FORM_READY},
            {"caption": "Integer and float fields with - / + buttons", "move": PADDING},
            {"click": INPUT, "wait_after": PLUS, "hold": 600},
            {"caption": "The buttons appear while the field is edited"},
            {"click": PLUS, "hold": 500},
            {"click": PLUS, "hold": 500},
            {"caption": "One tap per step, within the bounds of the view", "move": INPUT, "hold": 800},
            {"click": PLUS},
            {"click": PLUS},
            {"click": PLUS},
            {"click": PLUS, "hold": 600},
            {"caption": "At the maximum, + is disabled", "move": PLUS, "hold": 1500},
            {"click": MINUS, "hold": 800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self._english_names()
        self.capture_gif(self._gif_steps(), lang="en_US")
