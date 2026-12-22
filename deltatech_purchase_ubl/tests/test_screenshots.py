# © 2026 Deltatech
# Dorin Hongu <dhongu(@)gmail(.)com>
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant a modulului — generate în timpul testelor, în RO.
#
# Acoperă ecranele care lipseau din fișă:
#   - previzualizarea cu o linie GALBENĂ (produs găsit doar după nume) — cazul pentru care
#     nu exista exemplu pe staging; seedăm aici toate trei culorile în același tabel, ca
#     fișa să poată arăta legenda completă într-o singură captură;
#   - activitatea „Import SPV necesită verificare" + nota colorată din chatter (19.0.1.4.0),
#     comportament care nu există în nicio bază locală, deci nu putea fi pozat manual;
#   - pașii 1, 2, 5 și 6 (butonul, opțiunile, comanda importată, factura);
#   - previzualizarea ca dialog, cu coloana „Acțiune" și opțiunile importului, și pasul de
#     rezultat cu butonul „Deschide comanda de achiziție" (19.0.1.4.14).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_purchase_ubl,l10n_ro_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import json
import unittest
from base64 import b64encode

from odoo import Command
from odoo.tests import tagged

from .test_process_attachments import _xml_invoice

try:
    from odoo.addons.l10n_ro_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None


def _open_wizard(wizard_id):
    """JS: deschide wizard-ul ca dialog peste ecranul curent, ca să i se vadă subsolul.

    Deschis direct prin URL, wizard-ul se randează ca pagină, fără butoanele din <footer>
    și fără opțiunile de sub tabel."""
    action = {
        "type": "ir.actions.act_window",
        "name": "Import factură",
        "res_model": "purchase.ubl.import.wizard",
        "res_id": wizard_id,
        "views": [[False, "form"]],
        "target": "new",
    }
    return (
        "(async () => {"
        f"await odoo.__WOWL_DEBUG__.root.env.services.action.doAction({json.dumps(action)});"
        "await new Promise((r) => setTimeout(r, 1500));"
        "document.activeElement && document.activeElement.blur();"
        "})()"
    )


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPurchaseUblScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_purchase_ubl"

    @classmethod
    def setUpClass(cls):
        # `l10n_ro_doc_screenshots` trăiește în repo-ul l10n_ro_ent și lipsește adesea din
        # CI-ul suitei deltatech: fără garda asta clasa cade pe `object` și setUpClass
        # crapă pe `prepare_ro_company`.
        if ScreenshotCase is None:
            raise unittest.SkipTest("l10n_ro_doc_screenshots indisponibil")
        super().setUpClass()
        # Capturile se fac pe **compania demo a localizării RO** (`base.demo_company_ro`,
        # „RO Company" în RON, cu plan de conturi RO). Nu pe compania principală: aceea e
        # în USD și moneda nu mai poate fi schimbată o dată ce există note contabile
        # („You cannot change the currency of the company since some journal items already
        # exist") — `prepare_ro_company` înghite acea eroare, iar capturile ieșeau în $.
        company = cls.prepare_demo_company()
        # `cls.env` rulează ca superuser, a cărui companie rămâne cea principală: fără
        # rescrierea contextului, înregistrările seedate ar cădea pe compania greșită.
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=[company.id], lang="ro_RO"))
        # Compania demo RO nu are depozit (spre deosebire de compania principală), iar fără
        # el `purchase.order.picking_type_id` rămâne null și `create` cade pe constrângerea
        # NOT NULL din bază.
        if not cls.env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1):
            cls.env["stock.warehouse"].create({"name": "Depozit Central", "code": "DPC", "company_id": company.id})

        env = cls.env
        cls.vendor = env["res.partner"].create(
            {
                "name": "Furnizor Materiale SRL",
                "is_company": True,
                "vat": "RO12345674",
                "supplier_rank": 1,
                "country_id": env.ref("base.ro").id,
            }
        )

        # VERDE — produs cu cod de furnizor: potrivire sigură.
        cls.prod_green = env["product.product"].create({"name": "Cot PVC 110 mm", "type": "consu", "is_storable": True})
        env["product.supplierinfo"].create(
            {
                "partner_id": cls.vendor.id,
                "product_tmpl_id": cls.prod_green.product_tmpl_id.id,
                "product_id": cls.prod_green.id,
                "product_code": "FM-COT-110",
                "price": 12.50,
            }
        )

        # GALBEN — produs al cărui NUME coincide exact cu descrierea din factură, dar
        # fără cod de furnizor și fără cod de bare: matcherul cade pe potrivirea după nume.
        # Numele trebuie să fie UNIC în bază — `_match_product_detailed` acceptă potrivirea
        # după nume doar la un singur rezultat (`len(products) == 1`).
        cls.prod_yellow = env["product.product"].create(
            {"name": "Teu PVC 110 x 50 mm", "type": "consu", "is_storable": True}
        )

        cls.xml_preview = _xml_invoice(
            invoice_id="FMS-2026-00418",
            issue_date="2026-10-15",
            due_date="2026-11-14",
            order_ref="PO-DEMO-UBL",
            supplier_vat="12345674",
            supplier_name="Furnizor Materiale SRL",
            lines=[
                {
                    "code": "FM-COT-110",
                    "name": "Cot PVC 110 mm",
                    "qty": "40",
                    "price": "12.50",
                    "line_total": "500.00",
                    "tax": "21",
                },
                {
                    # fără cod de furnizor → matcherul ajunge la potrivirea după nume (GALBEN)
                    "code": "",
                    "name": "Teu PVC 110 x 50 mm",
                    "qty": "15",
                    "price": "18.00",
                    "line_total": "270.00",
                    "tax": "21",
                },
                {
                    # nici cod, nici nume cunoscut → nicio potrivire (ROȘU)
                    "code": "FM-RED-063",
                    "name": "Reductie PVC 110/63 mm",
                    "qty": "8",
                    "price": "9.20",
                    "line_total": "73.60",
                    "tax": "21",
                },
            ],
        )

        # Comanda rămâne FĂRĂ linii, intenționat. `action_preview` restrânge potrivirea la
        # produsele de pe comandă (`_match_product_on_order_detailed`) când comanda are deja
        # linii — acolo cazul „potrivire doar după nume" nu poate apărea deloc. Potrivirea
        # completă (cod → nume → variante de nume) rulează doar pe o comandă goală, care e și
        # scenariul real al fișei: comandă creată din mesajul SPV, fără linii.
        cls.po_preview = env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "company_id": company.id,
                "partner_ref": "PO-DEMO-UBL",
            }
        )

        # Wizardul în starea „preview": exact ecranul pe care îl vede operatorul după
        # ce apasă Preview, cu cele trei culori în tabel.
        cls.wizard = (
            env["purchase.ubl.import.wizard"]
            .with_context(active_model="purchase.order", active_id=cls.po_preview.id)
            .create(
                {
                    "data_file": b64encode(cls.xml_preview),
                    "filename": "FMS-2026-00418.xml",
                    "order_id": cls.po_preview.id,
                    "update_prices": True,
                    "create_bill": True,
                }
            )
        )
        cls.wizard.action_preview()

        # --- Rezultatul importului (19.0.1.4.14) -----------------------------------------
        # Același XML pe o comandă nouă, importat cu acțiunile implicite: linia roșie rămâne
        # pe „Ignoră". Wizard-ul ajunge în starea „done", cu jurnalul și butonul care
        # deschide comanda.
        cls.po_done = env["purchase.order"].create(
            {"partner_id": cls.vendor.id, "company_id": company.id, "partner_ref": "PO-DEMO-UBL-2"}
        )
        cls.wizard_done = (
            env["purchase.ubl.import.wizard"]
            .with_context(active_model="purchase.order", active_id=cls.po_done.id)
            .create(
                {
                    "data_file": b64encode(cls.xml_preview),
                    "filename": "FMS-2026-00418.xml",
                    "order_id": cls.po_done.id,
                    "create_bill": False,
                }
            )
        )
        cls.wizard_done.action_preview()
        cls.wizard_done.action_confirm_import()

        # --- Pașii 1–2: butonul de pe comandă și fereastra înainte de previzualizare -------
        cls.po_start = env["purchase.order"].create(
            {"partner_id": cls.vendor.id, "company_id": company.id, "partner_ref": "PO-DEMO-UBL-0"}
        )
        cls.wizard_start = (
            env["purchase.ubl.import.wizard"]
            .with_context(active_model="purchase.order", active_id=cls.po_start.id)
            .create(
                {
                    "data_file": b64encode(cls.xml_preview),
                    "filename": "FMS-2026-00418.xml",
                    "order_id": cls.po_start.id,
                    # opțiunile bifate implicit din acțiunea de pe comandă
                    "update_prices": True,
                    "create_bill": True,
                }
            )
        )

        # --- Pașii 5–6: comanda confirmată, importată cu factură ---------------------------
        cls.po_bill = env["purchase.order"].create(
            {"partner_id": cls.vendor.id, "company_id": company.id, "partner_ref": "PO-DEMO-UBL-3"}
        )
        # Facturarea pe cantitatea comandată, ca factura să se poată crea fără recepție.
        (cls.prod_green | cls.prod_yellow).product_tmpl_id.write({"purchase_method": "purchase"})
        cls.po_bill.button_confirm()
        cls.wizard_bill = (
            env["purchase.ubl.import.wizard"]
            .with_context(active_model="purchase.order", active_id=cls.po_bill.id)
            .create(
                {
                    "data_file": b64encode(cls.xml_preview),
                    "filename": "FMS-2026-00418.xml",
                    "order_id": cls.po_bill.id,
                }
            )
        )
        cls.wizard_bill.action_preview()
        cls.wizard_bill.action_confirm_import()

        # --- Scenariul activității (19.0.1.4.0) -------------------------------------
        # Comandă creată „din mesajul SPV": XML cu o linie pe care matcherul nu o poate
        # plasa, importată headless cu `purchase_ubl_no_new_products` — exact fluxul
        # automat. Rezultatul: notă colorată în chatter + activitate de verificare.
        cls.po_activity = env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "company_id": company.id,
                "partner_ref": "PO-DEMO-SPV",
                "user_id": env.ref("base.user_admin").id,
                "order_line": [
                    Command.create({"product_id": cls.prod_green.id, "product_qty": 40, "price_unit": 12.50})
                ],
            }
        )
        xml_activity = _xml_invoice(
            invoice_id="FMS-2026-00419",
            issue_date="2026-10-15",
            due_date="2026-11-14",
            order_ref="PO-DEMO-SPV",
            supplier_vat="12345674",
            supplier_name="Furnizor Materiale SRL",
            lines=[
                {
                    "code": "FM-NECUNOSCUT-01",
                    "name": "Racord flexibil 3/4 inch",
                    "qty": "6",
                    "price": "24.00",
                    "line_total": "144.00",
                    "tax": "21",
                }
            ],
        )
        att = env["ir.attachment"].create(
            {
                "name": "FMS-2026-00419.xml",
                "datas": b64encode(xml_activity),
                "mimetype": "application/xml",
                "res_model": "purchase.order",
                "res_id": cls.po_activity.id,
            }
        )
        env["ir.config_parameter"].sudo().set_param("deltatech_purchase_ubl.auto_import", "True")
        cls.po_activity.with_context(purchase_ubl_no_new_products=True)._process_attachments_for_post([], [att.id], {})
        cls.env.flush_all()

    def test_capture_fise(self):
        # Garda de seed: dacă scenariile nu s-au construit, capturile ar arăta ecrane
        # goale, iar fișa ar promite ce nu se vede. Mai bine picăm aici.
        self.assertEqual(
            self.wizard.line_ids.filtered(lambda l: l.match_type == "name").mapped("name"),
            ["Teu PVC 110 x 50 mm"],
            "Seed-ul trebuie să producă exact o linie GALBENĂ (potrivire după nume)",
        )
        self.assertTrue(
            self.po_activity.activity_ids.filtered(
                lambda a: a.summary in ("Import SPV necesită verificare", "SPV import needs review")
            ),
            "Seed-ul trebuie să producă activitatea de verificare pe comandă",
        )
        self.assertEqual(self.po_activity.currency_id.name, "RON", "Capturile trebuie să iasă în RON, nu în USD")
        self.assertEqual(
            self.wizard.line_ids.mapped("line_action"),
            ["product", "product", "skip"],
            'Linia roșie trebuie să fie pe „Ignoră" implicit, celelalte pe „Folosește produsul"',
        )
        self.assertEqual(self.wizard_done.state, "done")

        self.assertTrue(self.po_bill.invoice_ids, "Seed-ul trebuie să producă factura furnizorului")

        # Pasul 8: factura electronică (SPV) primită înainte de recepția unei comenzi facturate
        # pe cantități primite: nu se leagă de comandă și păstrează liniile din XML (19.0.1.5.4).
        tire = self.env["product.product"].create(
            {"name": "Anvelopă 205/60 R16", "type": "consu", "is_storable": True, "purchase_method": "receive"}
        )
        po_spv = self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "order_line": [Command.create({"product_id": tire.id, "product_qty": 2, "price_unit": 116.46})],
            }
        )
        po_spv.button_confirm()
        spv_bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.vendor.id,
                "invoice_origin": po_spv.name,
                "ref": "FMS-2026-00512",
                "invoice_date": "2026-12-07",
                "invoice_line_ids": [
                    Command.create(
                        {
                            "product_id": tire.id,
                            "quantity": 2,
                            "price_unit": 116.46,
                            "tax_ids": po_spv.order_line.tax_ids.ids,
                        }
                    )
                ],
            }
        )
        spv_bill._link_bill_origin_to_purchase_orders()
        self.env.flush_all()
        self.assertFalse(spv_bill.invoice_line_ids.purchase_line_id, "Factura SPV nu trebuie legată de comandă")
        self.assertTrue(spv_bill.amount_total, "Factura SPV trebuie să-și păstreze liniile din XML")
        self.capture_screenshots(
            [
                # Pasul 1: butonul „Import factură" din bara comenzii (①).
                {
                    "url": f"id={self.po_start.id}&model=purchase.order&view_type=form",
                    "name": "01_comanda_buton_import.png",
                    "wait": ".o_form_view",
                    "highlight": ["button:has-text('Import factură')"],
                    "settle": 2000,
                },
                # Pasul 2: fereastra cu fișierul încărcat și opțiunile importului (①②③).
                {
                    "url": f"id={self.po_start.id}&model=purchase.order&view_type=form",
                    "name": "02_optiuni_import.png",
                    "wait": ".o_form_view",
                    "eval": _open_wizard(self.wizard_start.id),
                    "eval_wait": 2500,
                    "highlight": [
                        ".modal div[name='update_prices']",
                        ".modal div[name='create_bill']",
                        ".modal button[name='action_preview']",
                    ],
                    "settle": 2000,
                },
                # Pasul 5: comanda după import, cu liniile preluate din factură.
                {
                    "url": f"id={self.po_bill.id}&model=purchase.order&view_type=form",
                    "name": "05_comanda_dupa_import.png",
                    "wait": ".o_form_view",
                    "settle": 2500,
                    "full": True,
                },
                # Pasul 6: factura furnizorului creată din XML, în ciornă.
                {
                    "url": f"id={self.po_bill.invoice_ids[:1].id}&model=account.move&view_type=form",
                    "name": "06_factura_furnizor.png",
                    "wait": ".o_form_view",
                    "highlight": ["div[name='ref']"],
                    "settle": 2500,
                    "full": True,
                },
                # Previzualizarea cu toate trei culorile; bulina ① indică linia galbenă.
                {
                    "url": f"id={self.wizard.id}&model=purchase.ubl.import.wizard&view_type=form",
                    "name": "03_preview_linie_galbena.png",
                    "wait": ".o_list_view",
                    "highlight": ["tr.o_data_row:has-text('Teu PVC 110 x 50 mm')"],
                    "settle": 2500,
                    "full": True,
                },
                # Previzualizarea ca dialog: coloana „Acțiune" (① linia roșie, pe „Ignoră")
                # și opțiunile importului de sub tabel (②).
                {
                    "url": f"id={self.po_preview.id}&model=purchase.order&view_type=form",
                    "name": "08_preview_actiune_linie.png",
                    "wait": ".o_form_view",
                    "eval": _open_wizard(self.wizard.id),
                    "eval_wait": 2500,
                    "highlight": [
                        ".modal tr.o_data_row:has-text('Reductie PVC') td[name='line_action']",
                        ".modal div[name='create_bill']",
                    ],
                    "settle": 2000,
                },
                # Rezultatul importului: jurnalul și butonul care deschide comanda (①).
                {
                    "url": f"id={self.po_bill.id}&model=purchase.order&view_type=form",
                    "name": "04_rezultat_deschide_comanda.png",
                    "wait": ".o_form_view",
                    "eval": _open_wizard(self.wizard_bill.id),
                    "eval_wait": 2500,
                    "highlight": [".modal button[name='action_open_order']"],
                    "settle": 2000,
                },
                # Pasul 8: factura SPV primită înainte de recepție, cu liniile din XML (①
                # „Completare automată” goală = nelegată de comandă, ② liniile facturate).
                {
                    "url": f"id={spv_bill.id}&model=account.move&view_type=form",
                    "name": "10_factura_spv_inainte_de_receptie.png",
                    "wait": ".o_form_view",
                    "highlight": ["div[name='purchase_vendor_bill_id']", "div[name='invoice_line_ids']"],
                    "settle": 2500,
                    "full": True,
                },
                # Comanda din fluxul automat: nota colorată + activitatea de verificare.
                {
                    "url": f"id={self.po_activity.id}&model=purchase.order&view_type=form",
                    "name": "07_activitate_verificare.png",
                    "wait": ".o_form_view",
                    # `hide_chatter` e True IMPLICIT în mixin: fără asta captura ieșea
                    # fără nota colorată și fără activitate — exact ce trebuie să arate.
                    "hide_chatter": False,
                    "highlight": [".o-mail-Chatter"],
                    "settle": 4000,
                    "full": True,
                },
            ],
            viewport=(1700, 1100),
        )

        # Pasul 6, după „Confirmă": nota contabilă a facturii, pe tab-ul „Elemente jurnal".
        bill = self.po_bill.invoice_ids[:1]
        bill.action_post()
        self.env.flush_all()
        self.capture_screenshots(
            [
                {
                    "url": f"id={bill.id}&model=account.move&view_type=form",
                    "name": "09_factura_nota_contabila.png",
                    "wait": ".o_form_view",
                    "click_tab": "Elemente jurnal",
                    "settle": 2500,
                    "full": True,
                },
            ],
            viewport=(1700, 1100),
        )
