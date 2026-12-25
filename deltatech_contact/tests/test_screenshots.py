# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturile fișei consultant (RO, static/description/) și ale USAGE.md (EN, static/description/en/),
# din aceeași listă de shot-uri, plus GIF-ul demo pentru pagina Apps Store (static/description/en/demo.gif).
#
# În Odoo 20 comutatorul persoană/firmă din 19.0 a dispărut: `is_company` e calculat din codul fiscal,
# iar acțiunea Contacts pornește un contact nou cu `default_is_company`. Pagina „Personal Data” apare
# totuși la o persoană fără firmă (#4314): se ascunde doar la o firmă fără părinte și cu cod fiscal.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_contact,deltatech_doc_screenshots \
#       --test-tags=/deltatech_contact:TestContactScreenshots --stop-after-init
import unittest

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# CNP-ul persoanei din capturi și din GIF: 2 = femeie născută în 1900–1999, 900315 = 15 martie 1990
NEW_CNP = "2900315400018"
# persoana de contact: 1 = bărbat, 850101 = 1 ianuarie 1985
CHILD_CNP = "1850101123451"

# fila adăugată de modul nu are atributul name, deci o căutăm după etichetă
PERSONAL_TAB = {
    "ro_RO": ".o_notebook .nav-link:has-text('Date personale')",
    "en_US": ".o_notebook .nav-link:has-text('Personal Data')",
}


@tagged("-at_install", "post_install", "fise_screenshots")
class TestContactScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_contact"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.activate_ro_lang()
        cls.force_light_theme()
        romania = cls.env.ref("base.ro").id
        # date fictive; codul fiscal face din partener o firmă
        cls.company_partner = cls.env["res.partner"].create(
            {
                "name": "Agro Prod SRL",
                "vat": "RO14399840",
                "street": "Str. Morii nr. 5",
                "city": "Ploiești",
                "country_id": romania,
            }
        )
        # persoană fizică fără firmă și fără cod fiscal: are pagina „Personal Data”
        cls.person = cls.env["res.partner"].create(
            {
                "name": "Maria Ionescu",
                "street": "Str. Florilor nr. 12",
                "city": "Ploiești",
                "country_id": romania,
                "phone": "+40 722 000 111",
                "email": "maria.ionescu@example.com",
                "cnp": NEW_CNP,
                "birthdate": "1990-03-15",
                "gender": "female",
                "id_series": "PH",
                "id_nr": "123456",
                "id_issued_by": "SPCLEP Ploiești",
                "id_issued_at": "2020-06-01",
                "mean_transp": "B 123 ABC",
            }
        )
        # persoana de contact a firmei, pentru fereastra din pagina „Contacts” și afișarea fără firmă
        cls.env["ir.config_parameter"].sudo().set_str("contact.get_name_only", "1")
        cls.child = cls.env["res.partner"].create(
            {
                "name": "Andrei Popa",
                "parent_id": cls.company_partner.id,
                "type": "contact",
                "cnp": CHILD_CNP,
                "birthdate": "1985-01-01",
                "gender": "male",
                "id_series": "PH",
                "id_nr": "654321",
                "mean_transp": "PH 10 AGR",
            }
        )
        (cls.company_partner | cls.person | cls.child).lang = "ro_RO"
        # în Odoo 20 o firmă fără cod fiscal e numărată la „Persons”; companiile bazei primesc un cod
        # fiscal fictiv, ca lista filtrată să arate doar persoanele, ca într-o bază reală
        for index, partner in enumerate(
            cls.env["res.company"].sudo().search([]).partner_id.filtered(lambda p: not p.vat)
        ):
            partner.vat = f"RO{50000000 + index}"
        cls.action = cls.env.ref("contacts.action_contacts").id
        # aceeași acțiune Contacts, cu filtrul „Persons” activ la deschidere
        contacts_action = cls.env.ref("contacts.action_contacts")
        persons_action = contacts_action.copy(
            {"context": "{'search_default_type_person': 1}", "path": False, "name": contacts_action.name}
        )
        # fără „(copie)” în breadcrumb, în ambele limbi ale capturilor
        persons_action.with_context(lang="ro_RO").name = contacts_action.with_context(lang="ro_RO").name
        cls.persons_action = persons_action.id

    def _form(self, partner):
        return f"action={self.action}&id={partner.id}&model=res.partner&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._form(self.person),
                "name": "01_persoana_date_personale.png",
                "click_tab": {"ro_RO": "Date personale", "en_US": "Personal Data"},
                "highlight": ["div[name='cnp']", "div[name='birthdate']", "div[name='gender']"],
                "full": True,
            },
            {
                "url": self._form(self.company_partner),
                "name": "02_firma_fara_date_personale.png",
                "highlight": [".o_notebook .o_notebook_headers"],
                "full": True,
            },
            {
                "url": self._form(self.person),
                "name": "03_mijloc_transport.png",
                "click_tab": {"ro_RO": "Vânzări & Achiziții", "en_US": "Sales & Purchase"},
                "highlight": ["div[name='mean_transp']"],
                "full": True,
            },
            {
                "url": f"action={self.persons_action}&model=res.partner&view_type=list",
                "name": "04_filtru_persoane.png",
                "wait": ".o_list_view .o_data_row",
                "highlight": [".o_searchview_facet"],
            },
            {
                "url": self._form(self.company_partner),
                "name": "05_fereastra_persoana_firma.png",
                "click_btn": ".o_field_x2many .o_kanban_record:has-text('Andrei Popa')",
                "wait_after": ".modal .o_form_view",
                "highlight": [".modal div[name='cnp']"],
            },
            {
                "url": self._form(self.child),
                "name": "06_contact_fara_firma_in_nume.png",
                "highlight": [".o_breadcrumb"],
            },
        ]

    def test_capture_fise(self):
        # RO -> static/description/, pentru fișa consultant
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        """Demo-ul de pe pagina Apps: CNP-ul tastat completează singur data nașterii și sexul."""
        menu = self.env.ref("contacts.menu_contacts").id
        return [
            {"goto": f"action={self.action}&menu_id={menu}&model=res.partner&view_type=form"},
            {
                "caption": {
                    "ro_RO": "Un contact nou, persoană fizică",
                    "en_US": "A new contact, an individual",
                },
                "type": "Ioana Marin",
                "into": "name",
                "hold": 400,
            },
            {
                "caption": {
                    "ro_RO": "Datele de identitate au pagina lor",
                    "en_US": "Identity data has its own tab",
                },
                "click": PERSONAL_TAB,
            },
            {
                "caption": {"ro_RO": "Se introduce doar CNP-ul", "en_US": "Only the CNP is typed in"},
                "type": NEW_CNP,
                "into": "cnp",
            },
            {
                "caption": {
                    "ro_RO": "Data nașterii și sexul se completează din CNP",
                    "en_US": "Birthdate and gender are filled from the CNP",
                },
                # click pe fila deja activă: CNP-ul pierde focusul (onchange), fără să deschidă
                # calendarul câmpului următor, cum ar face Tab
                "click": PERSONAL_TAB,
                "hold": 2800,
            },
            {
                "caption": {
                    "ro_RO": "La salvare, CNP-ul e verificat",
                    "en_US": "On save, the CNP is checked",
                },
                "click": ".o_form_button_save",
                "wait_after": ".o_form_saved",
                "hold": 2200,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # suita deltatech are pagina Apps doar în engleză
        self.capture_gif(self._gif_steps(), lang="en_US")
