# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Glisor de interval" (RO) și, din aceleași shot-uri, pentru
# readme/USAGE.md (EN), plus GIF-ul demo (EN).
#
# Modulul nu schimbă niciun view standard și nu adaugă câmpuri. Demonstrația se face aici, doar în
# test: pe Contacte se creează câmpuri demo (Program de la / până la, Livrare de la / până la, Scor
# client) și view-uri moștenite care pun widget-ul pe ele; lista de contacte devine editabilă.
# Totul se creează în tranzacția testului.
#
# Rulare:
#   .venv/bin/python odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_widget_range_slider \
#       --test-tags=/deltatech_widget_range_slider:TestRangeSliderScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    try:
        from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
    except ImportError:
        ScreenshotCase = None

#: câmpurile demo: (nume, tip, eticheta EN, eticheta RO)
DEMO_FIELDS = [
    ("x_open_from", "float", "Opening hours", "Program"),
    ("x_open_to", "float", "Closing hour", "Ora închiderii"),
    ("x_delivery_from", "float", "Delivery window", "Fereastră de livrare"),
    ("x_delivery_to", "float", "Deliver until", "Livrare până la"),
    ("x_score", "integer", "Customer score", "Scor client"),
    ("x_discount", "float", "Maximum discount", "Discount maxim"),
]

FORM_ARCH = """
<data>
    <field name="category_id" position="after">
        <field name="x_open_from" widget="range_slider"
               options="{'end_field': 'x_open_to', 'min': 0, 'max': 24, 'step': 0.5, 'digits': [16, 1],
                         'tickmarks': True, 'show_tooltip': True}"/>
        <field name="x_delivery_from" widget="range_slider"
               options="{'end_field': 'x_delivery_to', 'min_field': 'x_open_from', 'max_field': 'x_open_to',
                         'step': 0.5, 'digits': [16, 1], 'show_tooltip': True}"/>
        <field name="x_delivery_to" digits="[16, 1]" readonly="ref == 'CONTRACT'"/>
        <field name="x_score" widget="range_slider" options="{'min': 0, 'max': 100, 'step': 5}"/>
        <field name="x_discount" widget="range_slider"
               options="{'min': 0, 'max': 30, 'step': 0.5, 'digits': [16, 1], 'unit': '%',
                         'editable_tooltip': True, 'tickmarks': True, 'tickmarks_labels': 7}"/>
    </field>
</data>
"""

LIST_ARCH = """
<data>
    <xpath expr="/list" position="attributes">
        <attribute name="editable">bottom</attribute>
    </xpath>
    <field name="email" position="before">
        <field name="x_delivery_from" widget="range_slider"
               options="{'end_field': 'x_delivery_to', 'min': 0, 'max': 24, 'step': 0.5, 'digits': [16, 1]}"/>
    </field>
</data>
"""

OPEN = ".o_field_widget[name='x_open_from']"
DELIVERY = ".o_field_widget[name='x_delivery_from']"
SCORE = ".o_field_widget[name='x_score']"
DISCOUNT = ".o_field_widget[name='x_discount']"
DISC_START = f"{DISCOUNT} .o_range_slider_handle[data-handle='start']"
DISC_INPUT = f"{DISCOUNT} .o_range_slider_tooltip input"
DELIVERY_TO_INPUT = ".o_field_widget[name='x_delivery_to'] input"
D_START = f"{DELIVERY} .o_range_slider_handle[data-handle='start']"
D_END = f"{DELIVERY} .o_range_slider_handle[data-handle='end']"
O_END = f"{OPEN} .o_range_slider_handle[data-handle='end']"
D_TRACK = f"{DELIVERY} .o_range_slider_track"
FORM_READY = f"{DELIVERY} .o_range_slider"

JS_HELPERS = """
// Numele bazei de test din meniul utilizatorului nu are ce căuta în manual.
if (!document.getElementById('range_slider_shots_css')) {
    const style = document.createElement('style');
    style.id = 'range_slider_shots_css';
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
const key = async (sel, k, times = 1) => {
    const el = await waitFor(sel);
    el.focus();
    for (let i = 0; i < times; i++) {
        el.dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true, cancelable: true}));
        await sleep(150);
    }
    await sleep(300);
};
const typeEnter = async (sel, value) => {
    const input = await waitFor(sel);
    input.focus();
    input.select();
    input.value = value;
    input.dispatchEvent(new Event('input', {bubbles: true}));
    input.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true}));
    await sleep(600);
};
const type = async (sel, value) => {
    const input = await waitFor(sel);
    input.focus();
    input.value = value;
    input.dispatchEvent(new Event('input', {bubbles: true}));
    input.dispatchEvent(new Event('change', {bubbles: true}));
    input.blur();
    await sleep(600);
};
"""


def scenario(body):
    """Scenariu JS asincron rulat în pagină înainte de captură."""
    return "(async () => {" + JS_HELPERS + body + "})()"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestRangeSliderScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_widget_range_slider"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots / l10n_ro_doc_screenshots indisponibil")
        super().setUpClass()
        cls.activate_ro_lang()
        cls.force_light_theme()
        partner_model = cls.env["ir.model"]._get("res.partner")
        cls.demo_fields = cls.env["ir.model.fields"]
        for name, ttype, label, _label_ro in DEMO_FIELDS:
            cls.demo_fields |= cls.env["ir.model.fields"].create(
                {"name": name, "model_id": partner_model.id, "ttype": ttype, "field_description": label}
            )
        cls._label_fields("ro_RO")
        View = cls.env["ir.ui.view"]
        View.create(
            {
                "name": "res.partner.form.range_slider.demo",
                "model": "res.partner",
                "inherit_id": cls.env.ref("base.view_partner_form").id,
                "arch": FORM_ARCH,
            }
        )
        View.create(
            {
                "name": "res.partner.list.range_slider.demo",
                "model": "res.partner",
                "inherit_id": cls.env.ref("base.view_partner_tree").id,
                "arch": LIST_ARCH,
            }
        )
        Partner = cls.env["res.partner"]
        values = {
            "lang": "ro_RO",
            "x_open_from": 7,
            "x_open_to": 20,
            "x_delivery_from": 9,
            "x_delivery_to": 17,
            "x_score": 70,
            "x_discount": 10,
        }
        # Formularul se salvează la navigare: fiecare captură are contactul ei.
        cls.partner = Partner.create({"name": "Brutăria Spicul", "city": "Cluj-Napoca", **values})
        cls.partner_keys = Partner.create({"name": "Cofetăria Dulce", "city": "Brașov", **values})
        cls.partner_limits = Partner.create({"name": "Florăria Iris", "city": "Iași", **values})
        cls.partner_invalid = Partner.create({"name": "Librăria Alfa", "city": "Sibiu", **values})
        cls.partner_tooltip = Partner.create({"name": "Papetăria Creion", "city": "Constanța", **values})
        cls.partner_mobile = Partner.create({"name": "Cafeneaua Boema", "city": "Timișoara", **values})
        cls.partner_list = Partner.create(
            {"name": "Atelierul Lemnul", "city": "Oradea", "lang": "ro_RO", "x_delivery_from": 8, "x_delivery_to": 12}
        )

        # Pe acest contact, expresia din view pune „până la” doar în citire.
        cls.partner_readonly = Partner.create({"name": "Patiseria Nor", "city": "Galați", "ref": "CONTRACT", **values})

        def form(partner):
            return f"/odoo/action-base.action_partner_form/{partner.id}"

        cls.form_path = form(cls.partner)
        cls.keys_path = form(cls.partner_keys)
        cls.limits_path = form(cls.partner_limits)
        cls.invalid_path = form(cls.partner_invalid)
        cls.mobile_path = form(cls.partner_mobile)
        cls.tooltip_path = form(cls.partner_tooltip)
        cls.readonly_path = form(cls.partner_readonly)
        cls.list_path = "/odoo/action-base.action_partner_form?view_type=list"

    @classmethod
    def _label_fields(cls, lang):
        """Etichetele câmpurilor demo în limba capturilor."""
        labels = {name: (label if lang == "en_US" else label_ro) for name, _t, label, label_ro in DEMO_FIELDS}
        for field in cls.demo_fields:
            field.with_context(lang=lang).field_description = labels[field.name]

    def _shots(self):
        return [
            {
                "path": self.form_path,
                "name": "01_formular_interval.png",
                "wait": FORM_READY,
                "eval_wait": 500,
                "highlight": [OPEN, DELIVERY, SCORE, DISCOUNT],
            },
            {
                "path": self.keys_path,
                "name": "02_maner_tastatura.png",
                "wait": FORM_READY,
                "eval": scenario(f'await key("{D_START}", "ArrowRight", 3);'),
                "eval_wait": 800,
                "highlight": [DELIVERY],
            },
            {
                "path": self.limits_path,
                "name": "03_limite_din_program.png",
                "wait": FORM_READY,
                "eval": scenario(
                    f'await key("{O_END}", "PageDown"); await key("{D_END}", "End"); document.activeElement.blur();'
                ),
                "eval_wait": 800,
                "highlight": [OPEN, DELIVERY],
            },
            {
                "path": self.invalid_path,
                "name": "04_validare_interval.png",
                "wait": FORM_READY,
                "eval": scenario(
                    f'await type("{DELIVERY_TO_INPUT}", "8"); await waitFor("{DELIVERY} .o_range_slider_error");'
                ),
                "eval_wait": 800,
                "highlight": [DELIVERY, ".o_form_button_save"],
            },
            {
                "path": self.list_path,
                "name": "05_lista_editabila.png",
                "wait": ".o_list_view",
                "eval": scenario(
                    """
                    const row = [...document.querySelectorAll('.o_data_row')].find(
                        (r) => /Atelierul Lemnul/.test(r.textContent)
                    );
                    const cell = row.querySelector(".o_data_cell[name='x_delivery_from']");
                    for (let i = 0; i < 5 && !document.querySelector(".o_selected_row .o_range_slider"); i++) {
                        cell.click();
                        await sleep(500);
                    }
                    await waitFor(".o_selected_row .o_range_slider");
                    await key(".o_selected_row .o_range_slider_handle[data-handle='end']", "ArrowRight", 4);
                    """
                ),
                "eval_wait": 800,
                "highlight": [".o_selected_row .o_data_cell[name='x_delivery_from']"],
            },
            {
                "path": self.tooltip_path,
                "name": "06_tooltip_editabil.png",
                "wait": f"{DISCOUNT} .o_range_slider",
                "eval": scenario(
                    f'await key("{DISC_START}", "F2"); await typeEnter("{DISC_INPUT}", "{self.typed_discount}");'
                ),
                "eval_wait": 800,
                "highlight": [DISCOUNT],
            },
            {
                "path": self.readonly_path,
                "name": "08_pana_la_doar_citire.png",
                "wait": f"{D_END}[aria-disabled='true']",
                "eval": scenario(f'await key("{D_END}", "ArrowRight", 3); await key("{D_START}", "ArrowRight", 2);'),
                "eval_wait": 800,
                "highlight": [DELIVERY, ".o_field_widget[name='x_delivery_to']"],
            },
        ]

    def _mobile_shots(self):
        return [
            {
                "path": self.mobile_path,
                "name": "07_mobil_formular.png",
                "wait": f"{DELIVERY} .o_range_slider_large",
                "eval": scenario(
                    f'await waitFor("{D_START}"); document.querySelector("{D_START}").scrollIntoView({{block: "center"}});'
                ),
                "eval_wait": 600,
                "highlight": [f".o_wrap_input:has({DELIVERY})"],
            },
        ]

    def _capture(self, lang="ro_RO"):
        # Valoarea tastată în tooltip, cu separatorul zecimal al limbii; se aliniază la pas (12,5).
        self.typed_discount = "12,3" if lang == "ro_RO" else "12.3"
        self.capture_screenshots(self._shots(), lang=lang)
        self.capture_screenshots(self._mobile_shots(), viewport=(390, 844), lang=lang)

    def test_capture_fise(self):
        # Capturile fișei sunt în română, inclusiv numele companiei.
        self.env.company.name = "Compania Mea SRL"
        self._capture()

    def _english(self):
        """Etichete și limba contactelor în engleză pe capturile EN (USAGE.md, Apps Store)."""
        self._label_fields("en_US")
        self.env["res.partner"].search([("lang", "=", "ro_RO")]).lang = "en_US"

    def test_capture_usage(self):
        self._english()
        self._capture(lang="en_US")

    def _gif_steps(self):
        return [
            {"path": self.form_path, "wait": FORM_READY},
            {"caption": "A from-to interval on one track", "move": D_TRACK, "hold": 800},
            {"click": D_START, "hold": 400},
            {"caption": "Arrow keys move the focused handle by one step"},
            {"press": "ArrowRight", "hold": 300},
            {"press": "ArrowRight", "hold": 300},
            {"press": "ArrowRight", "hold": 600},
            {"caption": "The handles never cross", "click": D_END, "hold": 400},
            {"press": "Home", "hold": 1200},
            {"caption": "Limits can come from other fields of the record", "move": OPEN, "hold": 1500},
            {"caption": "Or type the exact value in the tooltip", "click": DISC_START, "hold": 400},
            {"press": "F2", "hold": 300},
            {"type": "12.5", "into": DISC_INPUT, "clear": True},
            {"press": "Enter", "hold": 1500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self._english()
        self.capture_gif(self._gif_steps(), lang="en_US")
