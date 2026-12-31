# © 2026 Terrabit Solutions
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa consultant „Tipuri de documente" — generate în timpul testelor:
# în RO pentru fișă (static/description/) și în EN (static/description/en/) pentru readme/USAGE.md.
#
# Rulare (bază nouă; fără l10n_ro testul se sare, cu „0 tests"):
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_record_type,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_record_type:TestRecordTypeScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest

from odoo import SUPERUSER_ID, Command
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Grupează lista comenzilor după „Tip comandă" din meniul căutării (textul opțiunii depinde de limbă).
GROUP_BY_TYPE = """() => {
    const label = document.documentElement.lang.startsWith('ro') ? 'Tip comandă' : 'Order Type';
    const t = document.querySelector('.o_searchview_dropdown_toggler');
    t.click();
    return new Promise((res) => setTimeout(() => {
        const item = [...document.querySelectorAll('.o_dropdown_container .o_menu_item, .o-dropdown-item')]
            .find((e) => e.textContent.trim() === label);
        if (item) { item.click(); }
        t.click();
        // grupurile desfăcute arată comenzile, nu doar contorul de rânduri
        setTimeout(() => {
            document.querySelectorAll('.o_group_header').forEach((g) => g.click());
            res();
        }, 1000);
    }, 800));
}"""

# Doar tab-ul „Valori implicite": mixinul nu are clip pe selector, deci ascundem restul ecranului,
# iar autotrim decupează fundalul rămas.
ONLY_NOTEBOOK = """() => {
    // „important": bara de control are clase Bootstrap d-flex (!important)
    const hide = (e) => e.style.setProperty('display', 'none', 'important');
    document.querySelectorAll('.o_main_navbar, .o_control_panel').forEach(hide);
    const nb = document.querySelector('.o_form_sheet .o_notebook');
    [...nb.parentElement.children].forEach((e) => { if (e !== nb) { hide(e); } });
    // bulinele numerotate de pe antetul tabelului nu trebuie tăiate
    document.querySelectorAll('.o_notebook, .o_notebook *').forEach((e) => {
        e.style.overflow = 'visible';
    });
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestRecordTypeScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_record_type"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        # planul de conturi RO, cu TVA 21% pe vânzări și achiziții
        company = cls.prepare_ro_company(name="Demo Tipuri SRL")
        # utilizatorul implicit de test nu are drepturi de vânzări; rămânem în compania RO
        cls.env = cls.env(user=SUPERUSER_ID, context=dict(cls.env.context, allowed_company_ids=[company.id]))
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        # câmpul „Rute" de pe tip apare doar cu „Trasee în mai mulți pași", depozitul comenzii doar cu mai multe depozite
        groups = [
            "stock.group_adv_location",
            "stock.group_stock_multi_warehouses",
            "sales_team.group_sale_manager",
            "purchase.group_purchase_manager",
            "account.group_account_invoice",
        ]
        admin.group_ids = [Command.link(env.ref(xmlid).id) for xmlid in groups]

        ro = env.ref("base.ro").id
        cls.partner = env["res.partner"].create({"name": "Client Demo SRL", "country_id": ro})
        cls.supplier = env["res.partner"].create({"name": "Furnizor Demo SRL", "country_id": ro})
        # facturare la cantitatea comandată: factura de furnizor se generează fără recepție
        cls.product = env["product.product"].create(
            {
                "name": "Produs demo",
                "type": "consu",
                "list_price": 100.0,
                "purchase_method": "purchase",
            }
        )
        term = env.ref("account.account_payment_term_30days", raise_if_not_found=False) or env[
            "account.payment.term"
        ].search([], limit=1)
        route = env["stock.route"].create({"name": "Livrare directă", "sale_selectable": True})
        # denumiri lizibile în capturi (în loc de cele tehnice ale bazei de test)
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit central", "code": "DC"})
        warehouse.in_type_id.name = "Recepții"
        pricelist = env["product.pricelist"].create(
            {"name": "Listă de prețuri RON", "currency_id": company.currency_id.id}
        )
        cls.partner.property_product_pricelist = pricelist

        def default_value(model, field_name, value, field_type):
            return Command.create(
                {
                    "field_id": env["ir.model.fields"]._get(model, field_name).id,
                    "field_name": field_name,
                    "field_value": value,
                    "field_type": field_type,
                }
            )

        # tip de vânzare cu valori implicite (textul se scrie între apostrofuri — se evaluează cu safe_eval)
        cls.type_wholesale = env["record.type"].create(
            {
                "name": "Vânzare en-gros",
                "model": "sale.order",
                "route_ids": [Command.set(route.ids)],
                "default_values_ids": [
                    default_value("sale.order", "client_order_ref", "'Comandă en-gros'", "char"),
                    default_value("sale.order", "payment_term_id", str(term.id), "id"),
                ],
            }
        )
        cls.type_retail = env["record.type"].create({"name": "Vânzare retail", "model": "sale.order"})

        # tip care pune vânzătorul, echipa și depozitul punctului de lucru din Cluj; clientul are alt
        # vânzător, cu alt depozit implicit: alegerea clientului după tip nu le mai schimbă pe ofertă
        cls.warehouse_cluj = env["stock.warehouse"].create({"name": "Depozit Cluj", "code": "CJ"})
        salesman_groups = [Command.set([env.ref("sales_team.group_sale_salesman").id])]
        cls.agent_cluj = env["res.users"].create(
            {
                "name": "Ioana Pop",
                "login": "agent_cluj_rt",
                "company_id": company.id,
                "company_ids": [Command.set(company.ids)],
                "group_ids": salesman_groups,
            }
        )
        cls.agent_buc = env["res.users"].create(
            {
                "name": "Andrei Ionescu",
                "login": "agent_buc_rt",
                "company_id": company.id,
                "company_ids": [Command.set(company.ids)],
                "group_ids": salesman_groups,
            }
        )
        cls.agent_buc.with_company(company).property_warehouse_id = warehouse
        cls.team_cluj = env["crm.team"].create(
            {"name": "Vânzări Cluj", "company_id": company.id, "member_ids": [Command.link(cls.agent_cluj.id)]}
        )
        cls.type_cluj = env["record.type"].create(
            {
                "name": "Vânzare Cluj",
                "model": "sale.order",
                "default_values_ids": [
                    default_value("sale.order", "user_id", str(cls.agent_cluj.id), "id"),
                    default_value("sale.order", "team_id", str(cls.team_cluj.id), "id"),
                    default_value("sale.order", "warehouse_id", str(cls.warehouse_cluj.id), "id"),
                ],
            }
        )
        cls.partner_buc = env["res.partner"].create(
            {
                "name": "Client București SRL",
                "country_id": ro,
                "user_id": cls.agent_buc.id,
                "property_product_pricelist": pricelist.id,
            }
        )

        # al doilea jurnal de achiziții: tipul „Achiziție marfă" îl completează pe comandă,
        # iar comanda îl transmite facturii de furnizor (purchase.py, _prepare_invoice)
        cls.journal_goods = env["account.journal"].create(
            {"name": "Achiziții marfă", "code": "AMF", "type": "purchase", "company_id": company.id}
        )
        cls.type_purchase = env["record.type"].create(
            {
                "name": "Achiziție marfă",
                "model": "purchase.order",
                "default_values_ids": [
                    default_value("purchase.order", "journal_id", str(cls.journal_goods.id), "id"),
                ],
            }
        )
        cls.type_invoice = env["record.type"].create({"name": "Factură servicii", "model": "account.move"})

        # comandă de vânzare cu tip, prin formular: onchange-ul tipului aplică valorile implicite
        so_form = Form(env["sale.order"])
        so_form.partner_id = cls.partner
        so_form.so_type = cls.type_wholesale
        so_form.user_id = admin
        with so_form.order_line.new() as so_line:
            so_line.product_id = cls.product
            so_line.product_uom_qty = 10
            so_line.price_unit = 100.0
        cls.so_typed = so_form.save()
        cls.term = term
        # ofertă pe care s-a ales întâi tipul, apoi clientul (cu alt vânzător și alt depozit)
        quote_form = Form(env["sale.order"])
        quote_form.so_type = cls.type_cluj
        quote_form.partner_id = cls.partner_buc
        with quote_form.order_line.new() as quote_line:
            quote_line.product_id = cls.product
            quote_line.product_uom_qty = 4
            quote_line.price_unit = 100.0
        cls.so_type_first = quote_form.save()
        # comenzi confirmate, pentru grupare
        for type_, qty in ((cls.type_wholesale, 20), (cls.type_retail, 2)):
            order = env["sale.order"].create(
                {
                    "partner_id": cls.partner.id,
                    "so_type": type_.id,
                    "order_line": [
                        Command.create({"product_id": cls.product.id, "product_uom_qty": qty, "price_unit": 100.0})
                    ],
                }
            )
            order.action_confirm()
        # utilizator fără dreptul de a confirma fără tip
        cls.operator = env["res.users"].create(
            {
                "name": "Operator Vânzări",
                "login": "operator_tip",
                "password": "operator_tip",
                "company_id": company.id,
                "company_ids": [Command.set(company.ids)],
                "group_ids": [
                    Command.set([env.ref("base.group_user").id, env.ref("sales_team.group_sale_salesman").id])
                ],
            }
        )
        # comandă fără tip, pe care operatorul nu o poate confirma (regula „Doar documentele proprii")
        cls.so_untyped = env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "user_id": cls.operator.id,
                "order_line": [Command.create({"product_id": cls.product.id})],
            }
        )
        # comandă de achiziție cu tip, prin formular: jurnalul vine din valorile implicite ale tipului
        po_form = Form(env["purchase.order"])
        po_form.partner_id = cls.supplier
        po_form.po_type = cls.type_purchase
        po_form.user_id = admin
        with po_form.order_line.new() as po_line:
            po_line.product_id = cls.product
            po_line.product_qty = 5
            po_line.price_unit = 60.0
        cls.po = po_form.save()
        # confirmare + factură de furnizor generată din comandă, în jurnalul comenzii
        cls.po.button_confirm()
        cls.po.action_create_invoice()
        cls.bill = cls.po.invoice_ids
        cls.bill.invoice_date = cls.bill.date  # altfel câmpul obligatoriu apare gol, cu roșu
        # factură de client (ciornă) cu tip
        cls.invoice = env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.partner.id,
                "invoice_type": cls.type_invoice.id,
                "invoice_user_id": admin.id,
                "invoice_line_ids": [
                    Command.create({"name": "Servicii de consultanță", "quantity": 1, "price_unit": 1000.0})
                ],
            }
        )
        cls.act_sale_types = env.ref("deltatech_record_type.action_sale_order_type").id
        cls.act_orders = env.ref("sale.action_orders").id
        env.flush_all()

    def _check_seed(self):
        # datele din capturi provin din fluxul real (onchange-ul tipului, recalcularea, _prepare_invoice)
        self.assertEqual(self.so_typed.client_order_ref, "Comandă en-gros")
        self.assertEqual(self.so_typed.payment_term_id, self.term)
        self.assertEqual(self.so_type_first.user_id, self.agent_cluj)
        self.assertEqual(self.so_type_first.team_id, self.team_cluj)
        self.assertEqual(self.so_type_first.warehouse_id, self.warehouse_cluj)
        self.assertEqual(self.po.journal_id, self.journal_goods)
        self.assertEqual(self.bill.move_type, "in_invoice")
        self.assertEqual(self.bill.journal_id, self.journal_goods)

    def _shots(self):
        return [
            # 1. Formularul tipului de vânzare
            {
                "url": f"id={self.type_wholesale.id}&model=record.type&view_type=form",
                "name": "01_tip_vanzare_formular.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": ["div[name='name']", "div[name='user_ids']"],
                "full": True,
            },
            # 2. Valorile implicite ale tipului — doar notebook-ul
            {
                "url": f"id={self.type_wholesale.id}&model=record.type&view_type=form",
                "name": "02_valori_implicite.png",
                "wait": ".o_form_view .o_notebook",
                "eval": ONLY_NOTEBOOK,
                "eval_wait": 500,
                "settle": 2000,
                "highlight": [
                    "th[data-name='value_ref'], td[name='value_ref']",
                    "th[data-name='field_value'], td[name='field_value']",
                ],
                "full": True,
            },
            # 3. Lista tipurilor de vânzare
            {
                "url": f"action={self.act_sale_types}&view_type=list",
                "name": "03_lista_tipuri.png",
                "wait": ".o_list_view",
                "settle": 2000,
            },
            # 4. Comanda de vânzare cu tip
            {
                "url": f"id={self.so_typed.id}&model=sale.order&view_type=form",
                "name": "04_comanda_vanzare_tip.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "highlight": ["div[name='so_type']"],
                "full": True,
            },
            # 5. Oferta cu tipul ales întâi, apoi clientul: vânzătorul, echipa și depozitul rămân cele din tip
            {
                "url": f"id={self.so_type_first.id}&model=sale.order&view_type=form",
                "name": "05_oferta_tip_apoi_client.png",
                "wait": ".o_form_view",
                "click_tab": "Other Info",
                "settle": 2500,
                "highlight": [
                    "div[name='so_type']",
                    "div[name='user_id']",
                    "div[name='team_id']",
                    "div[name='warehouse_id']",
                ],
                "full": True,
            },
            # 7. Comanda de achiziție cu tip și jurnalul „Achiziții marfă" (tab „Alte informații")
            {
                "url": f"id={self.po.id}&model=purchase.order&view_type=form",
                "name": "07_comanda_achizitie_tip.png",
                "wait": ".o_form_view",
                "click_tab": "Other Info",
                "settle": 2500,
                "hide_fields": ["receipt_status"],
                "highlight": ["div[name='po_type']", "div[name='journal_id']"],
                "full": True,
            },
            # 8. Factura de furnizor generată din comandă, în jurnalul comenzii
            {
                "url": f"id={self.bill.id}&model=account.move&view_type=form",
                "name": "08_factura_furnizor_jurnal.png",
                "wait": ".o_form_view",
                "settle": 2500,
                "highlight": ["div[name='journal_div']"],
                "full": True,
            },
            # 9. Factura cu tip (tab „Alte informații")
            {
                "url": f"id={self.invoice.id}&model=account.move&view_type=form",
                "name": "09_factura_tip.png",
                "wait": ".o_form_view",
                "click_tab": "Other Info",
                "settle": 2500,
                "highlight": ["[name='invoice_type']"],
                "full": True,
            },
            # 10. Comenzi de vânzare grupate pe tip
            {
                "url": f"action={self.act_orders}&view_type=list",
                "name": "10_grupare_pe_tip.png",
                "wait": ".o_list_view",
                "eval": GROUP_BY_TYPE,
                "eval_wait": 2000,
                "settle": 2000,
            },
        ]

    def _blocked_shots(self):
        # 6. Blocarea la confirmare — cu un utilizator care nu are dreptul de excepție
        return [
            {
                "url": f"id={self.so_untyped.id}&model=sale.order&view_type=form",
                "name": "06_blocare_confirmare.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_confirm']",
                "wait_after": ".o_form_view",
                "settle": 4000,
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self._check_seed()
        self.capture_screenshots(self._shots())
        self.capture_screenshots(self._blocked_shots(), login="operator_tip")

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self._check_seed()
        self.capture_screenshots(self._shots(), lang="en_US")
        self.capture_screenshots(self._blocked_shots(), login="operator_tip", lang="en_US")
