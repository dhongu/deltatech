# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Bară cu praguri" (RO) și, din aceleași shot-uri, pentru
# readme/USAGE.md (EN), plus GIF-ul demo (EN).
#
# Modulul nu are ecrane proprii. Demonstrația se face aici, doar în test: pe Contacte se creează
# trei câmpuri Json demo (ore de suport, buget, locuri de depozitare) și un view moștenit care pune
# widget-ul pe ele, iar pagina de portal „Contul meu" primește aceeași bară prin șablonul QWeb.
# Totul se creează în tranzacția testului.
#
# Rulare (portal e necesar doar pentru captura paginii de portal):
#   .venv/bin/python odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_widget_threshold_bar,portal,deltatech_doc_screenshots \
#       --test-tags=/deltatech_widget_threshold_bar:TestThresholdBarScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

#: câmpurile demo: (nume, eticheta EN, eticheta RO)
DEMO_FIELDS = [
    ("x_support_hours", "Support hours", "Ore de suport"),
    ("x_budget", "Project budget", "Buget proiect"),
    ("x_storage", "Storage places", "Locuri de depozitare"),
]

FORM_ARCH = """
<data>
    <field name="category_id" position="after">
        <field name="x_support_hours" widget="threshold_bar"/>
        <field name="x_budget" widget="threshold_bar"/>
        <field name="x_storage" widget="threshold_bar" options="{'show_labels': false}"/>
    </field>
</data>
"""

# Aceeași valoare ca pe formular, dată șablonului QWeb în atributul bar_data.
PORTAL_ARCH = """
<data>
    <xpath expr="//div[hasclass('o_portal_my_home')]" position="before">
        <div class="card mt-4 o_threshold_demo">
            <div class="card-body">
                <h5 class="card-title mb-3">%(title)s</h5>
                <t t-set="usage" t-value="{'value': 64.5, 'max': 84, 'tooltip': '64:30 / 60:00 / 70:00',
                    'thresholds': [{'value': 60, 'label': '60:00'}, {'value': 70, 'label': '70:00'}]}"/>
                <t t-call="deltatech_widget_threshold_bar.threshold_bar" bar_data="usage"/>
                <p class="text-muted mt-3 mb-0">%(text)s</p>
            </div>
        </div>
    </xpath>
</data>
"""

HOURS = ".o_field_widget[name='x_support_hours']"
BUDGET = ".o_field_widget[name='x_budget']"
STORAGE = ".o_field_widget[name='x_storage']"
READY = f"{HOURS} .o_threshold_bar_track"

# Numele bazei de test din meniul utilizatorului nu are ce căuta în manual.
HIDE_DB_NAME = """() => {
    const style = document.createElement('style');
    style.textContent = '.oe_topbar_name mark { display: none !important; }';
    document.head.appendChild(style);
}"""


def usage(value, first, second, maximum=None, pattern="%s"):
    """Valoarea unui câmp demo: două praguri, cu etichetele și tooltip-ul formatate la fel."""
    data = {
        "value": value,
        "thresholds": [{"value": t, "label": pattern % t} for t in (first, second)],
        "tooltip": " / ".join(pattern % t for t in (value, first, second)),
    }
    if maximum:
        data["max"] = maximum
    return data


def hours(value):
    """Orele de suport, cu 60 de ore incluse și o toleranță până la 70, scrise ca ore:minute."""
    text = f"{int(value)}:{round(value % 1 * 60):02d}"
    return {
        "value": value,
        "thresholds": [{"value": 60, "label": "60:00"}, {"value": 70, "label": "70:00"}],
        "max": 84,
        "tooltip": f"{text} / 60:00 / 70:00",
    }


@tagged("-at_install", "post_install", "fise_screenshots")
class TestThresholdBarScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_widget_threshold_bar"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if not cls.env.ref("portal.portal_my_home", raise_if_not_found=False):
            raise unittest.SkipTest("captura paginii de portal cere modulul portal")
        cls.activate_ro_lang()
        cls.force_light_theme()
        partner_model = cls.env["ir.model"]._get("res.partner")
        cls.demo_fields = cls.env["ir.model.fields"].create(
            [
                {"name": name, "model_id": partner_model.id, "ttype": "json", "field_description": label}
                for name, label, _label_ro in DEMO_FIELDS
            ]
        )
        cls.env["ir.ui.view"].create(
            {
                "name": "res.partner.form.threshold_bar.demo",
                "model": "res.partner",
                "inherit_id": cls.env.ref("base.view_partner_form").id,
                "arch": FORM_ARCH,
            }
        )
        Partner = cls.env["res.partner"]
        cls.partner_green = Partner.create(
            {
                "name": "Atelier Brad SRL",
                "city": "Brașov",
                "lang": "ro_RO",
                "x_support_hours": hours(42.0),
                "x_budget": usage(5200, 8000, 10000, 12000),
                "x_storage": usage(18, 40, 50, 60),
            }
        )
        cls.partner = Partner.create(
            {
                "name": "Brutăria Spicul",
                "city": "Cluj-Napoca",
                "lang": "ro_RO",
                "x_support_hours": hours(64.5),
                "x_budget": usage(9100, 8000, 10000, 12000),
                "x_storage": usage(44, 40, 50, 60),
            }
        )
        cls.partner_over = Partner.create(
            {
                "name": "Cofetăria Dulce",
                "city": "Iași",
                "lang": "ro_RO",
                "x_support_hours": hours(78.25),
                "x_budget": usage(11300, 8000, 10000, 12000),
                "x_storage": usage(57, 40, 50, 60),
            }
        )

    def _localize(self, lang):
        """Etichetele câmpurilor demo, cardul din portal și limba contactelor, în limba capturilor."""
        english = lang == "en_US"
        for field, (_name, label, label_ro) in zip(self.demo_fields, DEMO_FIELDS, strict=True):
            field.with_context(lang=lang).field_description = label if english else label_ro
        texts = {
            "title": "Support hours this month" if english else "Ore de suport în luna curentă",
            "text": (
                "60 hours are included. Between 60 and 70 hours you are in the tolerance."
                if english
                else "Abonamentul include 60 de ore. Între 60 și 70 de ore sunteți în toleranță."
            ),
        }
        self.env["ir.ui.view"].create(
            {
                "name": "portal.my.home.threshold_bar.demo",
                "type": "qweb",
                "inherit_id": self.env.ref("portal.portal_my_home").id,
                "arch": PORTAL_ARCH % texts,
            }
        )
        self.env.company.name = "My Company" if english else "Compania Mea SRL"
        (self.partner_green | self.partner | self.partner_over).lang = lang

    @staticmethod
    def _form(partner):
        return f"/odoo/action-base.action_partner_form/{partner.id}"

    def _shots(self):
        common = {"wait": READY, "eval": HIDE_DB_NAME}
        return [
            {
                **common,
                "path": self._form(self.partner_green),
                "name": "01_zona_verde.png",
                "highlight": [HOURS, BUDGET, STORAGE],
            },
            {
                **common,
                "path": self._form(self.partner),
                "name": "02_intre_praguri.png",
                "highlight": [HOURS],
            },
            {
                **common,
                "path": self._form(self.partner_over),
                "name": "03_peste_ultimul_prag.png",
                "highlight": [HOURS],
            },
            {
                "path": "/my/home",
                "name": "04_pagina_portal.png",
                "wait": ".o_threshold_demo .o_threshold_bar_track",
                "highlight": [".o_threshold_demo .o_threshold_bar"],
            },
        ]

    def test_capture_fise(self):
        self._localize("ro_RO")
        self.capture_screenshots(self._shots(), viewport=(1500, 800))

    def test_capture_usage(self):
        self._localize("en_US")
        self.capture_screenshots(self._shots(), viewport=(1500, 800), lang="en_US")

    def _gif_steps(self):
        return [
            {"path": self._form(self.partner_green), "wait": READY, "eval": HIDE_DB_NAME},
            {"caption": "One bar shows the value and its thresholds", "move": HOURS, "hold": 2200},
            {"caption": "Without labels, the thresholds are thin lines", "move": STORAGE, "hold": 2000},
            {"path": self._form(self.partner), "wait": READY, "eval": HIDE_DB_NAME},
            {"caption": "Past the first threshold, the bar turns yellow", "move": HOURS, "hold": 2500},
            {"path": self._form(self.partner_over), "wait": READY, "eval": HIDE_DB_NAME},
            {"caption": "Past the last one, the part over is hatched", "move": HOURS, "hold": 2500},
            {"path": "/my/home", "wait": ".o_threshold_demo .o_threshold_bar_track"},
            {"caption": "Customers see the same bar on the portal", "move": ".o_threshold_demo", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self._localize("en_US")
        self.capture_gif(self._gif_steps(), lang="en_US")
