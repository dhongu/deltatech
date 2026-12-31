# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Asistent pe pași pentru wizard-urile din backend" (RO) și,
# din aceleași shot-uri, pentru readme/USAGE.md (EN), plus GIF-ul demo (EN).
#
# Exemplul real e wizard-ul standard Setări › Traduceri › Import / Export › Export traducere
# (base.action_wizard_lang_export), declarat ca asistent pe pași de modul. Nu se seedează
# date: fiecare shot deschide wizard-ul și îl duce până la ecranul pozat prin JS (eval).
# Modul dezvoltator (?debug=1) e necesar pentru meniul Traduceri și pentru editorul de cod
# al domeniului.
#
# Rulare:
#   .venv/bin/python odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_widget_wizard \
#       --test-tags=/deltatech_widget_wizard:TestStepWizardScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    try:
        from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
    except ImportError:
        ScreenshotCase = None

WIZARD_PATH = "/odoo/action-base.action_wizard_lang_export?debug=1"
WIZARD_READY = ".modal .o_step_wizard .o_step_wizard_step.o_step_current"
NEXT = ".modal-footer .o_step_wizard_next"
BACK = ".modal-footer .o_step_wizard_back"
EXPORT = ".modal-footer button[name='act_getfile']"

# Funcții ajutătoare JS, puse în fața fiecărui scenariu din ``eval``
JS_HELPERS = """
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
const click = async (sel) => { (await waitFor(sel)).click(); await sleep(500); };
const currentStep = async (index) =>
    waitFor(`.modal .o_step_wizard_step:nth-child(${index}).o_step_current`);
const next = async (index) => { await click("__NEXT__"); await currentStep(index); };
const chooseModel = async (search, names) => {
    await click(".modal input.o_radio_input[data-value='model']");
    const input = await waitFor(".modal .o_field_widget[name='model_id'] input");
    input.focus();
    input.value = search;
    input.dispatchEvent(new Event('input', {bubbles: true}));
    let item = null;
    const start = Date.now();
    while (!item && Date.now() - start < 10000) {
        await sleep(200);
        item = [...document.querySelectorAll('.o-autocomplete--dropdown-item')].find(
            (i) => names.includes(i.textContent.trim())
        );
    }
    if (!item) { throw new Error('model not found: ' + search); }
    item.click();
    await sleep(800);
};
const setDomain = async (domain) => {
    const area = await waitFor('.modal .o_domain_selector_debug_container textarea');
    area.value = domain;
    area.dispatchEvent(new Event('input', {bubbles: true}));
    area.dispatchEvent(new Event('change', {bubbles: true}));
    await sleep(800);
};
""".replace("__NEXT__", NEXT)


def scenario(body):
    """Scenariu JS asincron rulat în pagină înainte de captură."""
    return "(async () => {" + JS_HELPERS + body + "})()"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestStepWizardScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_widget_wizard"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots / l10n_ro_doc_screenshots indisponibil")
        super().setUpClass()
        cls.activate_ro_lang()
        cls.force_light_theme()

    def _shots(self):
        return [
            {
                "path": "/odoo/action-base.res_lang_act_window?debug=1",
                "name": "01_meniu_export_traducere.png",
                "wait": ".o_list_view",
                "click_btn": "button[data-menu-xmlid='base.menu_translation']",
                "wait_after": ".dropdown-menu [data-menu-xmlid='base.menu_wizard_lang_export']",
                "highlight": [
                    "button[data-menu-xmlid='base.menu_translation']",
                    ".dropdown-menu [data-menu-xmlid='base.menu_wizard_lang_export']",
                ],
            },
            {
                "path": WIZARD_PATH,
                "name": "02_pas1_limba_format.png",
                "wait": WIZARD_READY,
                "highlight": [".modal .o_step_wizard_progress", ".modal .o_step_wizard_content", NEXT],
            },
            {
                "path": WIZARD_PATH,
                "name": "03_pas2_model_obligatoriu.png",
                "wait": WIZARD_READY,
                "eval": scenario(
                    """
                    await next(2);
                    await click(".modal input.o_radio_input[data-value='model']");
                    await click("__SEL__");
                    await waitFor(".modal .o_field_widget[name='model_id'].o_field_invalid");
                    await waitFor('.o_notification');
                    """.replace("__SEL__", NEXT)
                ),
                "eval_wait": 1000,
                "highlight": [
                    ".modal .o_field_widget[name='model_id']",
                    ".o_notification",
                    ".modal .o_step_wizard_step:nth-child(1)",
                    BACK,
                ],
            },
            {
                "path": WIZARD_PATH,
                "name": "04_pas2_domeniu_invalid.png",
                "wait": WIZARD_READY,
                "eval": scenario(
                    """
                    await next(2);
                    await chooseModel('res.country', ['Country', 'Țară']);
                    await setDomain("[('id', '=', 'abc')]");
                    await click("__SEL__");
                    await waitFor('.o_error_dialog');
                    """.replace("__SEL__", NEXT)
                ),
                "eval_wait": 1000,
                "highlight": [".o_error_dialog .modal-body"],
            },
            {
                "path": WIZARD_PATH,
                "name": "05_rezumat.png",
                "wait": WIZARD_READY,
                "eval": scenario(
                    """
                    await next(2);
                    await chooseModel('res.country', ['Country', 'Țară']);
                    await setDomain("[('code', 'in', ['RO', 'MD'])]");
                    await next(3);
                    await waitFor('.modal .o_step_wizard_summary');
                    """
                ),
                "eval_wait": 1000,
                "highlight": [".modal .o_step_wizard_summary", EXPORT],
            },
            {
                "path": WIZARD_PATH,
                "name": "06_export_terminat.png",
                "wait": WIZARD_READY,
                "eval": scenario(
                    """
                    await next(2);
                    await chooseModel('res.country', ['Country', 'Țară']);
                    await setDomain("[('code', 'in', ['RO', 'MD'])]");
                    await next(3);
                    await click("__SEL__");
                    await waitFor('.modal .modal-body h2');
                    """.replace("__SEL__", EXPORT)
                ),
                "eval_wait": 1500,
                "highlight": [".modal .modal-body h2", ".modal .o_field_widget[name='data']"],
            },
        ]

    def _mobile_shots(self):
        return [
            {
                "path": WIZARD_PATH,
                "name": "07_mobil_pas2.png",
                "wait": ".modal .o_step_wizard_progress_small",
                "eval": scenario(
                    """
                    await click("__SEL__");
                    await sleep(800);
                    """.replace("__SEL__", NEXT)
                ),
                "highlight": [".modal .o_step_wizard_progress_small", BACK, NEXT],
            },
        ]

    def _capture(self, lang="ro_RO"):
        self.capture_screenshots(self._shots(), lang=lang)
        self.capture_screenshots(self._mobile_shots(), viewport=(390, 844), lang=lang)

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")

    def _gif_steps(self):
        return [
            {"path": WIZARD_PATH, "wait": WIZARD_READY},
            {"caption": "A long wizard, now split into numbered steps", "move": ".modal .o_step_wizard_progress"},
            {"caption": "Each step shows only its own fields", "move": ".modal .o_step_wizard_content", "hold": 800},
            {"click": NEXT, "wait_after": ".modal .o_step_wizard_step:nth-child(2).o_step_current"},
            {"caption": "Next checks the step before moving on"},
            {"click": ".modal input.o_radio_input[data-value='model']"},
            {"click": NEXT, "wait_after": ".modal .o_field_widget[name='model_id'].o_field_invalid", "hold": 1500},
            {"caption": "Fill in what is missing and go on"},
            {"type": "res.country", "into": ".modal .o_field_widget[name='model_id'] input"},
            {
                "wait": '.o-autocomplete--dropdown-item >> text="Country"',
                "click": '.o-autocomplete--dropdown-item >> text="Country"',
                "hold": 600,
            },
            {"click": NEXT, "wait_after": ".modal .o_step_wizard_summary"},
            {"caption": "A summary comes before the confirm button", "move": ".modal .o_step_wizard_summary"},
            {"move": EXPORT, "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
