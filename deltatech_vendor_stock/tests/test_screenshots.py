# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Stoc furnizor și stoc liber pe depozite pe comanda de vânzare",
# generate în timpul testelor: RO pentru fișa consultant, EN pentru readme/USAGE.md.
#
# Seed: compania are două depozite (București și Cluj), iar oferta are câte o linie pentru
# fiecare culoare a iconiței de disponibilitate:
#   - Cablu: stoc liber în depozitul comenzii                     -> verde;
#   - Priză: fără stoc azi, dar cu o recepție confirmată          -> cyan;
#   - Tablou: fără stoc, fără recepție, fără stoc la furnizor     -> roșu;
#   - Disjunctor: fără stoc în București, 30 buc. în Cluj, 200 buc. raportate de furnizor -> galben.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_vendor_stock,deltatech_doc_screenshots,sale_management \
#       --test-tags=/deltatech_vendor_stock:TestVendorStockScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Afișează coloanele opționale „Cantitate disponibilă la furnizor" și „Stoc/depozit" ale liniilor.
JS_SHOW_OPTIONAL_COLUMNS = """
async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector('.o_field_one2many[name=order_line] .o_optional_columns_dropdown_toggle').click();
    await sleep(800);
    const wanted = [/la furnizor|Vendor Quantity/, /Stoc\\/depozit|Stock\\/WH/];
    for (const item of document.querySelectorAll('.o_optional_columns_dropdown .o-dropdown-item')) {
        const input = item.querySelector('input');
        if (input && !input.checked && wanted.some((re) => re.test(item.textContent))) {
            input.click();
            await sleep(500);
        }
    }
    document.querySelector('.o_form_sheet .oe_title, .o_form_sheet').click();
    await sleep(1000);
}
"""

# Deschide popover-ul liniei cu disjunctorul și dă click pe depozitul Cluj din „Stoc liber pe depozite".
JS_OPEN_WAREHOUSE_FORECAST = """
async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const link = [...document.querySelectorAll('.o_popover a[role=button]')]
        .find((a) => a.textContent.includes('CLJ'));
    link.click();
    await sleep(4000);
}
"""

ORDER_LINE_ICON = "tr.o_data_row:has-text('Disjunctor') .o_widget_qty_at_date_widget a"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestVendorStockScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_vendor_stock"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.prepare_ro_company(name="RO Company")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        groups = ("sales_team.group_sale_manager", "stock.group_stock_manager", "stock.group_stock_multi_warehouses")
        for xmlid in groups:
            admin.sudo().group_ids = [Command.link(env.ref(xmlid).id)]
        env.flush_all()

        Warehouse = env["stock.warehouse"].sudo()
        cls.wh_main = Warehouse.search([("company_id", "=", company.id)], limit=1)
        cls.wh_main.write({"name": "Depozit București", "code": "BUC"})
        cls.wh_cluj = Warehouse.create({"name": "Depozit Cluj", "code": "CLJ", "company_id": company.id})

        # lista de prețuri creată la instalare e în USD; capturile se fac în RON
        env["product.pricelist"].sudo().search([]).currency_id = company.currency_id

        Partner = env["res.partner"].sudo()
        cls.vendor = Partner.create({"name": "Electro Distribuție SRL"})
        cls.customer = Partner.create({"name": "Instal Construct SRL"})

        Product = env["product.product"].sudo()

        def product(name, price):
            return Product.create(
                {
                    "name": name,
                    "is_storable": True,
                    "list_price": price,
                    "standard_price": price * 0.7,
                    "taxes_id": [Command.clear()],
                }
            )

        cls.p_cable = product("Cablu CYY-F 3x2,5 mm²", 6.5)
        cls.p_socket = product("Priză dublă Schuko", 24.0)
        cls.p_panel = product("Tablou electric 12 module", 145.0)
        cls.p_breaker = product("Disjunctor C16 1P", 21.0)

        Quant = env["stock.quant"].sudo()
        Quant._update_available_quantity(cls.p_cable, cls.wh_main.lot_stock_id, 120)
        Quant._update_available_quantity(cls.p_cable, cls.wh_cluj.lot_stock_id, 40)
        Quant._update_available_quantity(cls.p_breaker, cls.wh_cluj.lot_stock_id, 30)

        # stocul raportat de furnizor, pe linia lui din lista de prețuri a furnizorului
        cls.supplierinfo = (
            env["product.supplierinfo"]
            .sudo()
            .create(
                {
                    "partner_id": cls.vendor.id,
                    "product_tmpl_id": cls.p_breaker.product_tmpl_id.id,
                    "product_code": "C16-1P",
                    "price": 14.5,
                    "min_qty": 10,
                    "qty_available": 200,
                }
            )
        )

        # recepție confirmată pentru priză: va acoperi cererea, dar azi nu există stoc liber
        receipt = (
            env["stock.picking"]
            .sudo()
            .create(
                {
                    "partner_id": cls.vendor.id,
                    "picking_type_id": cls.wh_main.in_type_id.id,
                    "location_id": env.ref("stock.stock_location_suppliers").id,
                    "location_dest_id": cls.wh_main.lot_stock_id.id,
                    "move_ids": [
                        Command.create(
                            {
                                "product_id": cls.p_socket.id,
                                "product_uom_qty": 100,
                                "location_id": env.ref("stock.stock_location_suppliers").id,
                                "location_dest_id": cls.wh_main.lot_stock_id.id,
                            }
                        )
                    ],
                }
            )
        )
        receipt.action_confirm()

        cls.order = (
            env["sale.order"]
            .sudo()
            .create(
                {
                    "partner_id": cls.customer.id,
                    "warehouse_id": cls.wh_main.id,
                    "order_line": [
                        Command.create({"product_id": cls.p_cable.id, "product_uom_qty": 50}),
                        Command.create({"product_id": cls.p_socket.id, "product_uom_qty": 10}),
                        Command.create({"product_id": cls.p_panel.id, "product_uom_qty": 2}),
                        Command.create({"product_id": cls.p_breaker.id, "product_uom_qty": 20}),
                    ],
                }
            )
        )
        cls.settings_action = env.ref("sale.action_sale_config_settings")
        env.flush_all()

    @classmethod
    def _fit_for_apps(cls, path):
        """Ca în mixin (cel mult 1245 px, paletă de 256 de culori), dar cu paleta octree.

        Median cut-ul din mixin dă culorile paletei după aria lor: cele câteva zeci de pixeli
        verzi ai iconiței de disponibilitate ajung pe turcoazul Odoo, iar în captură verdele nu
        se mai deosebește de cyan, exact diferența pe care o explică fișa.
        """
        try:
            from PIL import Image  # noqa: PLC0415
        except ImportError:
            return
        img = Image.open(path).convert("RGB")
        if img.width > cls.APPS_MAX_WIDTH:
            height = round(img.height * cls.APPS_MAX_WIDTH / img.width)
            img = img.resize((cls.APPS_MAX_WIDTH, height), Image.LANCZOS)
        img.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(path, optimize=True)

    def _shots(self):
        order_url = f"id={self.order.id}&model=sale.order&view_type=form"
        return [
            # 1. Stocul raportat de furnizor, pe linia din lista de prețuri a furnizorului
            {
                "url": f"id={self.supplierinfo.id}&model=product.supplierinfo&view_type=form",
                "name": "01_furnizor_cantitate_disponibila.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": [".o_field_widget[name='qty_available']"],
            },
            # 2. Culorile iconiței, în Vânzări → Configurare → Setări, secțiunea Oferte și comenzi
            {
                "url": f"action={self.settings_action.id}",
                "name": "02_setari_culori.png",
                "wait": ".o_form_view",
                "timeout": 40000,
                "settle": 2500,
                "eval": "document.querySelector(\".o_field_widget[name='stock_color_fulfilled']\")"
                ".scrollIntoView({block: 'center'})",
                "highlight": [
                    ".o_field_widget[name='stock_color_fulfilled']",
                    ".o_field_widget[name='stock_color_fulfilled_no_free_qty']",
                    ".o_field_widget[name='stock_color_not_fulfilled']",
                    ".o_field_widget[name='stock_color_vendor_available']",
                ],
            },
            # 3. Oferta: iconițele colorate și coloanele opționale ale liniilor
            {
                "url": order_url,
                "name": "03_comanda_iconite_colorate.png",
                "wait": ".o_form_view .o_data_row",
                "settle": 2500,
                "eval": JS_SHOW_OPTIONAL_COLUMNS,
                "eval_wait": 1500,
                "highlight": [
                    ".o_field_one2many[name=order_line] th[data-name='vendor_qty_available']",
                    ".o_field_one2many[name=order_line] th[data-name='warehouse_stock']",
                ],
            },
            # 4. Popover-ul liniei cu disjunctorul: Stoc furnizor și Stoc liber pe depozite
            {
                "url": order_url,
                "name": "04_popover_stoc_furnizor_depozite.png",
                "wait": ".o_form_view .o_data_row",
                "settle": 2000,
                "click_btn": ORDER_LINE_ICON,
                "wait_after": ".o_popover",
                "highlight": [".o_popover tbody tr:has-text('CLJ')", ".o_popover tbody tr:last-child"],
            },
            # 5. Click pe depozitul Cluj: raportul de prognoză al produsului în acel depozit
            {
                "url": order_url,
                "name": "05_prognoza_depozit.png",
                "wait": ".o_form_view .o_data_row",
                "settle": 2500,
                "click_btn": ORDER_LINE_ICON,
                "wait_after": ".o_popover",
                "eval": JS_OPEN_WAREHOUSE_FORECAST,
                "eval_wait": 1500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")
