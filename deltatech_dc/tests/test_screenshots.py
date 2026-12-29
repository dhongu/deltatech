# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Declarația de conformitate" — generate în timpul testelor,
# pe compania „Demo Vopsele SRL" în RON: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md.
#
# Seedează o vopsea urmărită pe loturi, cu date de expirare, și un grund fără lot, ambele cu
# referințele de calitate completate; un lot cu data producerii; o comandă de vânzare livrată
# din acel lot și facturată. Declarațiile se generează în seed prin aceleași rapoarte pe care
# le apasă operatorul (lot, livrare, factură), ca numerele să fie aceleași în ambele limbi.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i l10n_ro,deltatech_dc,deltatech_doc_screenshots \
#       --test-tags=/deltatech_dc:TestDCScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest
from datetime import timedelta

from odoo import Command, fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Deschide meniul de acțiuni (⚙) al formularului, apoi submeniul Tipărire, și evidențiază
# cele două declarații de conformitate.
OPEN_PRINT_MENU = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.o_cp_action_menus button[data-hotkey="u"]').click();
    await sleep(1500);
    const print = [...document.querySelectorAll('.o-dropdown--menu button')]
        .find((b) => b.querySelector('.fa-print'));
    if (print) {
        print.click();
        await sleep(1200);
    }
    let n = 0;
    for (const item of document.querySelectorAll('.o-dropdown--menu .o_menu_item')) {
        const text = item.textContent.trim();
        if (/Declara(ție|tion) (de conformitate|of Conformity)/.test(text)) {
            n += 1;
            item.style.outline = '2px solid #f0802b';
            item.style.outlineOffset = '-2px';
            item.style.background = '#fde7cf';
            item.style.fontWeight = '600';
            item.insertAdjacentHTML('beforeend',
                `<span style="margin-left:8px;display:inline-block;min-width:20px;height:20px;`
                + `border-radius:10px;background:#f0802b;color:#fff;font-size:12px;`
                + `text-align:center;line-height:20px;">${n}</span>`);
        }
    }
    await sleep(400);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestDCScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_dc"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        company = cls.prepare_ro_company(name="Demo Vopsele SRL")
        # CUI cu cifra de control greșită: nu poate aparține unei firme reale, iar capturile
        # documentelor tipărite îl arată (în manual și pe Odoo Apps).
        company.partner_id.with_context(no_vat_validation=True).vat = "RO12345678"
        # „ID Companie” se vede pe formularul companiei: același număr ca în CUI
        company.company_registry = "12345678"
        company.dc_form_code = "FC-01"
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        groups = [
            "sales_team.group_sale_manager",
            "stock.group_stock_manager",
            "stock.group_production_lot",
        ]
        for xmlid in groups:
            group = env.ref(xmlid)
            admin.group_ids = [Command.link(group.id)]
            env.user.group_ids = [Command.link(group.id)]

        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.write({"name": "Depozit central", "code": "DEP"})
        for lang, name in (("en_US", "Delivery Orders"), ("ro_RO", "Livrări")):
            warehouse.out_type_id.with_context(lang=lang).name = name

        product = env["product.product"]
        cls.paint = product.create(
            {
                "name": "Vopsea lavabilă interior 15 L",
                "is_storable": True,
                "company_id": company.id,
                "tracking": "lot",
                "use_expiration_date": True,
                "expiration_time": 730,
                "use_time": 700,
                "list_price": 180,
                "standard_price": 110,
                "company_standard": "SF 02/2025",
                "data_sheet": "14",
                "technical_specification": "3",
                "standards": "SR EN 13300:2002. A se păstra la +5…+30 °C, ferit de îngheț și de soare.",
            }
        )
        cls.primer = product.create(
            {
                "name": "Grund acrilic 5 L",
                "company_id": company.id,
                "is_storable": True,
                "list_price": 65,
                "standard_price": 38,
                "company_standard": "SF 05/2025",
                "data_sheet": "21",
                "standards": "SR EN 1062-1:2004. A se păstra în ambalajul original, închis.",
            }
        )

        now = fields.Datetime.now()
        cls.lot = env["stock.lot"].create(
            {
                "name": "L2026-0412",
                "product_id": cls.paint.id,
                "company_id": company.id,
                "production_date": now - timedelta(days=12),
            }
        )
        quant = env["stock.quant"]
        quant._update_available_quantity(cls.paint, warehouse.lot_stock_id, 50, lot_id=cls.lot)
        quant._update_available_quantity(cls.primer, warehouse.lot_stock_id, 30)

        cls.client = env["res.partner"].create({"name": "Beta Construct SRL", "city": "Cluj-Napoca"})
        order = env["sale.order"].create(
            {
                "partner_id": cls.client.id,
                "client_order_ref": "CMD 118",
                "warehouse_id": warehouse.id,
                "order_line": [
                    Command.create({"product_id": cls.paint.id, "product_uom_qty": 10}),
                    Command.create({"product_id": cls.primer.id, "product_uom_qty": 4}),
                ],
            }
        )
        order.action_confirm()
        cls.picking = order.picking_ids
        cls.picking.action_assign()
        for move in cls.picking.move_ids:
            move.quantity = move.product_uom_qty
            move.picked = True
        cls.picking.button_validate()

        cls.invoice = order._create_invoices()
        cls.invoice.invoice_date = fields.Date.context_today(cls.invoice)
        cls.invoice.action_post()

        # Declarațiile, prin rapoartele pe care le tipărește operatorul: lot, livrare, factură.
        # Secvența repornește de la 1, ca numerele din capturi să nu depindă de testele rulate înainte.
        env.ref("deltatech_dc.sequence_dc").number_next_actual = 1
        report = "report.deltatech_dc.report_dc_"
        cls.dc_lot = env[report + "lot"]._get_report_values(cls.lot.ids)["docs"]
        env[report + "picking"]._get_report_values(cls.picking.ids)
        env[report + "invoice"]._get_report_values(cls.invoice.ids)
        env.flush_all()

    def _form(self, model, rec_id):
        return f"id={rec_id}&model={model}&view_type=form"

    def _shots(self):
        list_action = self.env.ref("deltatech_dc.action_deltatech_dc")
        return [
            {
                "url": self._form("product.template", self.paint.product_tmpl_id.id),
                "name": "01_produs_control_calitate.png",
                "wait": ".o_form_view",
                "click_tab": {"ro_RO": "Control calitate", "en_US": "Quality Control"},
                # tab-ul se randează după click: fără pauză, evidențierea nu găsește câmpurile
                "eval": "() => new Promise((resolve) => setTimeout(resolve, 1000))",
                "highlight": [
                    "div[name='company_standard']",
                    "div[name='data_sheet']",
                    "div[name='technical_specification']",
                    "div[name='standards']",
                ],
                "settle": 2000,
            },
            {
                "url": self._form("stock.lot", self.lot.id),
                "name": "02_lot_data_producere.png",
                "wait": ".o_form_view",
                "highlight": ["div[name='production_date']"],
                "settle": 2000,
            },
            self.report_shot("deltatech_dc.report_dc_lot", self.lot, "03_declaratie_din_lot.png"),
            {
                "url": self._form("stock.picking", self.picking.id),
                "name": "04_livrare_meniu_tiparire.png",
                "wait": ".o_form_view",
                "eval": OPEN_PRINT_MENU,
                "settle": 1500,
            },
            self.report_shot("deltatech_dc.report_dc_picking", self.picking, "05_declaratie_din_livrare.png"),
            self.report_shot("deltatech_dc.report_dc_form_2", self.picking, "06_declaratie_formular_2.png"),
            self.report_shot("deltatech_dc.report_dc_invoice", self.invoice, "07_declaratie_din_factura.png"),
            {
                "url": f"action={list_action.id}&view_type=list",
                "name": "08_lista_declaratii.png",
                "wait": ".o_list_view",
                "settle": 1500,
            },
            {
                "url": self._form("deltatech.dc", self.dc_lot.id),
                "name": "09_declaratie_formular.png",
                "wait": ".o_form_view",
                "settle": 1500,
            },
            {
                "url": self._form("res.company", self.env.company.id),
                "name": "10_companie_cod_formular.png",
                "wait": ".o_form_view",
                # loc pentru bulina evidențierii, care altfel acoperă prima literă a codului
                "eval": "() => { document.querySelector(\"div[name='dc_form_code']\").style.paddingLeft = '16px'; }",
                "highlight": ["div[name='dc_form_code']"],
                "settle": 2000,
            },
        ]

    def test_capture_fise(self):  # RO -> folderul capturilor, pentru fișă
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), lang="en_US")
