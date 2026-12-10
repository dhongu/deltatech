# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Capturile fișei consultant (RO, static/description/), cele pentru readme/USAGE.md (EN,
# static/description/en/) și GIF-ul demo al paginii Apps (en/demo.gif).
#
# Datele: 50 000 de contacte (lista Contacte, fără totaluri) și 2 000 de produse într-o listă
# declarată cu js_class="grid_table", editabilă, cu totalul prețului de vânzare.
#
# Rulare (contacts și product doar pentru date și meniuri; modulul depinde numai de web):
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_widget_grid_table,deltatech_doc_screenshots,contacts,product \
#       --test-tags=/deltatech_widget_grid_table:TestGridTableScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

PARTNERS = 50000
PRODUCTS = 2000

# derulează lista grilă la o fracțiune din înălțimea ei și lasă bucata de date să se încarce
SCROLL_JS = """async (fraction) => {
    const el = document.querySelector('.o_list_renderer');
    el.scrollTop = Math.round((el.scrollHeight - el.clientHeight) * fraction);
    await new Promise((r) => setTimeout(r, 1500));
}"""
GRID_ON_JS = """async () => {
    const btn = document.querySelector('.o_grid_table_switch');
    if (btn && !btn.classList.contains('active')) {
        btn.click();
        await new Promise((r) => setTimeout(r, 2000));
    }
}"""
GRID_OFF_JS = GRID_ON_JS.replace("!btn.classList", "btn.classList")


def _frozen_js(count):
    return f"""async () => {{
        document.querySelector('.o_grid_table_frozen_toggle').click();
        await new Promise((r) => setTimeout(r, 400));
        document.querySelector(".o_grid_table_frozen_choice[data-count='{count}']").click();
        await new Promise((r) => setTimeout(r, 800));
    }}"""


def _select_js(indexes):
    return f"""async () => {{
        const rows = [...document.querySelectorAll('.o_data_row')];
        for (const i of {list(indexes)}) {{
            rows[i].querySelector('.o_list_record_selector input').click();
            await new Promise((r) => setTimeout(r, 200));
        }}
        await new Promise((r) => setTimeout(r, 800));
    }}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestGridTableScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_widget_grid_table"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if "product.template" not in cls.env or not cls.env.ref("contacts.action_contacts", False):
            raise unittest.SkipTest("capturile cer modulele contacts și product")
        countries = [cls.env.ref(f"base.{code}") for code in ("ro", "md", "hu", "bg")]
        cities = ["București", "Cluj-Napoca", "Iași", "Timișoara", "Brașov", "Constanța"]
        Partner = cls.env["res.partner"].with_context(tracking_disable=True, mail_create_nolog=True)
        for start in range(0, PARTNERS, 5000):
            Partner.create(
                [
                    {
                        "name": f"Client {i:05d}",
                        "email": f"client{i:05d}@example.com",
                        "phone": f"+40 721 {i:06d}",
                        "city": cities[i % len(cities)],
                        "country_id": countries[i % len(countries)].id,
                        "street": f"Str. Fabricii nr. {i % 200 + 1}",
                        "zip": f"{100000 + i % 900000:06d}",
                        "function": "Achiziții",
                        "ref": f"CL-{i:05d}",
                        "website": f"https://client{i:05d}.example.com",
                    }
                    for i in range(start + 1, min(start + 5000, PARTNERS) + 1)
                ]
            )
        cls.env["product.template"].with_context(tracking_disable=True).create(
            [
                {
                    "name": f"Profil aluminiu {i:04d}",
                    "default_code": f"PA-{i:04d}",
                    "list_price": 10 + (i % 97) * 2.5,
                }
                for i in range(1, PRODUCTS + 1)
            ]
        )
        list_view = cls.env["ir.ui.view"].create(
            {
                "name": "product.template.grid.table.demo",
                "model": "product.template",
                "type": "list",
                "arch": """
                    <list js_class="grid_table" editable="top">
                        <field name="default_code"/>
                        <field name="name"/>
                        <field name="list_price" sum="Total"/>
                    </list>
                """,
            }
        )
        cls.product_action = (
            cls.env["ir.actions.act_window"]
            .create(
                {
                    "name": "Products (grid)",
                    "res_model": "product.template",
                    "view_mode": "list",
                    "view_id": list_view.id,
                }
            )
            .id
        )
        cls.contacts_action = cls.env.ref("contacts.action_contacts").id
        # o listă de contacte mai lată decât ecranul, pentru coloanele înghețate
        wide_view = cls.env["ir.ui.view"].create(
            {
                "name": "res.partner.grid.table.demo",
                "model": "res.partner",
                "type": "list",
                "arch": """
                    <list>
                        <field name="ref"/>
                        <field name="name"/>
                        <field name="function"/>
                        <field name="email"/>
                        <field name="phone"/>
                        <field name="street"/>
                        <field name="zip"/>
                        <field name="city"/>
                        <field name="country_id"/>
                        <field name="website"/>
                        <field name="lang"/>
                    </list>
                """,
            }
        )
        cls.wide_action, cls.country_action = (
            cls.env["ir.actions.act_window"]
            .create(
                [
                    {
                        "name": "Contacts (detailed)",
                        "res_model": "res.partner",
                        "view_mode": "list",
                        "view_id": wide_view.id,
                    },
                    {
                        "name": "Contacts by country",
                        "res_model": "res.partner",
                        "view_mode": "list",
                        "view_id": wide_view.id,
                        "context": "{'group_by': ['country_id']}",
                    },
                ]
            )
            .ids
        )

        # numele acțiunilor în ambele limbi ale capturilor
        names = {
            cls.product_action: "Produse (grilă)",
            cls.wide_action: "Contacte (detaliat)",
            cls.country_action: "Contacte pe țări",
        }
        for action_id, name in names.items():
            cls.env["ir.actions.act_window"].browse(action_id).with_context(lang="ro_RO").name = name

    def _contacts(self):
        return f"action={self.contacts_action}&model=res.partner&view_type=list"

    def _shots(self):
        contacts = self._contacts()
        products = f"action={self.product_action}&model=product.template&view_type=list"
        return [
            {
                "url": contacts,
                "name": "01_lista_standard_buton_grila.png",
                "wait": ".o_grid_table_switch",
                "eval": GRID_OFF_JS,
                "highlight": [".o_grid_table_switch_group", ".o_pager"],
            },
            {
                "url": contacts,
                "name": "02_grila_pornita.png",
                "wait": ".o_grid_table_switch",
                "eval": GRID_ON_JS,
                "eval_wait": 1500,
                "highlight": [".o_grid_table_switch", ".o_pager"],
            },
            {
                "url": contacts,
                "name": "03_derulare_mijloc.png",
                "wait": ".o_grid_table_switch.active",
                "eval": f"({SCROLL_JS})(0.5)",
                "eval_wait": 800,
            },
            {
                "url": products,
                "name": "04_js_class_totaluri.png",
                "wait": ".o_grid_table_switch.active",
                "highlight": [".o_grid_table_switch", "tfoot .o_list_number"],
            },
            {
                "url": products,
                "name": "05_totaluri_selectie.png",
                "wait": ".o_grid_table_switch.active",
                "eval": _select_js([0, 1, 2]),
                "highlight": [".o_selection_container, .o_list_selection_box", "tfoot .o_list_number"],
            },
            {
                "url": contacts,
                "name": "06_selectie_actiuni.png",
                "wait": ".o_grid_table_switch.active",
                "eval": f"""async () => {{
                    await ({_select_js([0, 1])})();
                    await ({SCROLL_JS})(1);
                    const rows = [...document.querySelectorAll('.o_data_row')];
                    rows[rows.length - 1].querySelector('.o_list_record_selector input').click();
                    await new Promise((r) => setTimeout(r, 600));
                    document.querySelector('.o_cp_action_menus .dropdown-toggle').click();
                    await new Promise((r) => setTimeout(r, 600));
                }}""",
                "eval_wait": 600,
                "highlight": [".o_cp_action_menus .dropdown-toggle"],
            },
            {
                "url": products,
                "name": "07_editare_in_linie.png",
                "wait": ".o_grid_table_switch.active",
                "eval": """async () => {
                    document.querySelector(".o_data_row .o_data_cell[name='list_price']").click();
                    await new Promise((r) => setTimeout(r, 800));
                    const input = document.querySelector(".o_selected_row [name='list_price'] input");
                    input.value = '125,00';
                    input.dispatchEvent(new Event('input', {bubbles: true}));
                    await new Promise((r) => setTimeout(r, 400));
                }""",
                "highlight": [".o_selected_row [name='list_price']"],
            },
            {
                "url": contacts,
                "name": "08_meniu_coloane_inghetate.png",
                "wait": ".o_grid_table_switch.active",
                "eval": """async () => {
                    document.querySelector('.o_grid_table_frozen_toggle').click();
                    await new Promise((r) => setTimeout(r, 600));
                }""",
                "highlight": [".o_grid_table_frozen_toggle", ".o_grid_table_frozen_choice[data-count='2']"],
            },
        ]

    def _narrow_shots(self):
        """Pe o fereastră îngustă, ca lista detaliată să deruleze spre dreapta."""
        country = f"action={self.country_action}&model=res.partner&view_type=list"
        return [
            {
                "url": f"action={self.wide_action}&model=res.partner&view_type=list",
                "name": "09_coloane_inghetate_derulare.png",
                "wait": ".o_grid_table_switch",
                "eval": f"""async () => {{
                    await ({GRID_ON_JS})();
                    await ({_frozen_js(2)})();
                    const el = document.querySelector('.o_list_renderer');
                    el.scrollLeft = el.scrollWidth;
                    await new Promise((r) => setTimeout(r, 800));
                }}""",
                "highlight": [".o_grid_table_frozen_toggle", "thead th:nth-child(3)"],
            },
            {
                "url": country,
                "name": "10_grupare_lista_standard.png",
                "wait": ".o_group_header",
                "eval": """async () => {
                    document.querySelector('.o_group_header').click();
                    await new Promise((r) => setTimeout(r, 1200));
                }""",
                "highlight": [".o_grid_table_frozen_toggle", ".o_group_header"],
            },
        ]

    def _capture(self, lang):
        self.capture_screenshots(self._shots(), lang=lang, hide_systray=True)
        wide, grouped = self._narrow_shots()
        self.capture_screenshots([wide], lang=lang, hide_systray=True, viewport=(800, 760))
        # lista grupată la 1000 px, ca paginarea grupului să încapă pe ecran
        self.capture_screenshots([grouped], lang=lang, hide_systray=True, viewport=(1000, 760))
        # fără preferințe rămase, ca limba următoare să pornească de la lista standard
        self.env["deltatech.grid.table.preference"].sudo().search([]).unlink()

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    def _gif_steps(self):
        return [
            {"goto": self._contacts(), "wait": ".o_grid_table_switch", "eval": f"({GRID_OFF_JS})()", "hold": 300},
            {"caption": "A list of 50,000 contacts: pages of 80 rows", "move": ".o_pager", "hold": 1400},
            {
                "caption": "One click on Grid: the whole list, without pages",
                "click": ".o_grid_table_switch",
                "wait_after": ".o_grid_table_switch.active",
                "hold": 1600,
            },
            {
                "caption": "Scroll anywhere: only the rows on screen are drawn",
                "eval": f"({SCROLL_JS})(0.5)",
                "hold": 1800,
            },
            {"caption": "", "eval": f"({SCROLL_JS})(1)", "hold": 1500},
            {
                "goto": f"action={self.wide_action}&model=res.partner&view_type=list",
                "wait": ".o_grid_table_switch",
                "eval": f"({GRID_ON_JS})()",
                "caption": "A wide list: freeze the first columns",
                "hold": 600,
            },
            {
                "click": ".o_grid_table_frozen_toggle",
                "wait_after": ".o_grid_table_frozen_choice",
                "hold": 500,
            },
            {"click": ".o_grid_table_frozen_choice[data-count='2']", "hold": 400},
            {
                "eval": """(() => { const el = document.querySelector('.o_list_renderer');
                    el.scrollLeft = el.scrollWidth; })()""",
                "caption": "They stay in place while the list scrolls to the right",
                "hold": 2200,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # suita deltatech are pagina Apps doar în engleză; fereastra îngustă face lista mai lată decât ecranul
        self.capture_gif(self._gif_steps(), lang="en_US", viewport=(820, 600), scale=1.0)
        self.env["deltatech.grid.table.preference"].sudo().search([]).unlink()
