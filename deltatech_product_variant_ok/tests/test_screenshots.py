# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Variante retrase din vânzare, achiziție sau POS": RO pentru fișă,
# EN (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (EN). Compania
# „Demo Textile SRL" în RON. Efectul în comanda de vânzare cere puntea
# `deltatech_sale_variant_ok`, care se instalează singură împreună cu `sale`.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_product_variant_ok,sale_management,purchase,l10n_ro,deltatech_doc_screenshots \
#       --test-tags=/deltatech_product_variant_ok:TestProductVariantOkScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Afișează o coloană opțională a listei, din meniul de coloane din capul tabelului.
SHOW_COLUMN_JS = """
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const showColumn = async (list, name) => {
        // câmpul „Variantă produs” din ofertă stă într-un grup de coloane, fără antet propriu:
        // starea se citește din bifa meniului, nu din capul tabelului
        const toggle = () => document.querySelector(`${list} .o_optional_columns button`);
        for (let i = 0; i < 40 && !toggle(); i++) await sleep(250);
        await sleep(800);
        toggle().click();
        await sleep(700);
        const box = document.querySelector(`.o-dropdown--menu input[name='${name}']`);
        if (!box.checked) box.click();
        await sleep(700);
        toggle().click();
        await sleep(600);
    };
"""

SHOW_COLUMNS = (
    "async () => {"
    + SHOW_COLUMN_JS
    + """
    await showColumn('.o_list_view', 'variant_sale_ok');
    await showColumn('.o_list_view', 'variant_purchase_ok');
    // coloanele de bifă sunt înguste: antetele se rup pe două rânduri în loc să se taie
    for (const name of ['variant_sale_ok', 'variant_purchase_ok']) {
        for (const el of document.querySelectorAll(`th[data-name='${name}'] *`)) {
            el.classList.remove('text-truncate');
            el.style.whiteSpace = 'normal';
        }
    }
}"""
)

# contur direct pe bife: bulina numerotată a mixinului ar acoperi tocmai căsuța de bifat
OUTLINE_JS = """() => {
    for (const name of %s) {
        const el = document.querySelector(`div[name='${name}']`).parentElement;
        el.style.outline = '3px solid #f0820e';
        el.style.outlineOffset = '4px';
        el.style.marginRight = '12px';
    }
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProductVariantOkScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_product_variant_ok"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if "sale.order" not in cls.env or "purchase.order" not in cls.env:
            raise unittest.SkipTest("Capturile cer aplicațiile sale și purchase")
        company = cls.prepare_ro_company(name="Demo Textile SRL")
        assert company.currency_id.name == "RON"
        env = cls.env(context=dict(cls.env.context, lang="ro_RO"))
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
        for xmlid in (
            "product.group_product_variant",
            "sales_team.group_sale_manager",
            "purchase.group_purchase_manager",
        ):
            admin.group_ids = [Command.link(env.ref(xmlid).id)]
        # fără taxele implicite ale companiei de test (15%), care nu sunt cote RO
        company.write({"account_sale_tax_id": False, "account_purchase_tax_id": False})

        attribute = env["product.attribute"].create(
            {
                "name": "Mărime",
                "create_variant": "always",
                "value_ids": [Command.create({"name": name}) for name in ("S", "M", "L", "XL")],
            }
        )

        def template(name, code, price):
            record = env["product.template"].create(
                {
                    "name": name,
                    "type": "consu",
                    "list_price": price,
                    "attribute_line_ids": [
                        Command.create(
                            {"attribute_id": attribute.id, "value_ids": [Command.set(attribute.value_ids.ids)]}
                        )
                    ],
                }
            )
            for variant in record.product_variant_ids:
                size = variant.product_template_attribute_value_ids.name
                variant.default_code = f"{code}-{size}"
            return record

        cls.polo = template("Tricou polo din bumbac", "TP", 89.0)
        cls.hoodie = template("Hanorac colecția de iarnă", "HN", 179.0)
        cls.variant_xl = cls.polo.product_variant_ids.filtered(
            lambda p: p.product_template_attribute_value_ids.name == "XL"
        )
        cls.variant_xl.variant_sale_ok = False
        # toate variantele retrase din vânzare: produsul se debifează singur
        cls.hoodie.product_variant_ids.variant_sale_ok = False
        assert cls.polo.sale_ok and not cls.hoodie.sale_ok and cls.hoodie.purchase_ok

        customer = env["res.partner"].create(
            {"name": "Magazin Exemplu SRL", "city": "Brașov", "country_id": env.ref("base.ro").id}
        )
        # lista de prețuri implicită a fost creată în USD, înainte de trecerea companiei pe RON
        env["product.pricelist"].search([]).currency_id = company.currency_id
        cls.order = env["sale.order"].create({"partner_id": customer.id})
        assert cls.order.currency_id.name == "RON"
        env.flush_all()

        # în 20.0 nu mai există meniul „Variante produs”: lista se deschide din butonul „Variante” al produsului
        cls.act_variants = env.ref("product.product_variant_action").id
        cls.menu_variants = env.ref("sale.menu_product_template_action").id
        cls.act_templates = env.ref("sale.product_template_action").id
        cls.menu_templates = env.ref("sale.menu_product_template_action").id
        cls.act_orders = env.ref("sale.action_quotations_with_onboarding").id
        cls.menu_orders = env.ref("sale.menu_sale_quotations").id

    # ------------------------------------------------------------------
    def _variant_url(self, variant):
        return (
            f"action={self.act_variants}&menu_id={self.menu_variants}&active_id={variant.product_tmpl_id.id}"
            f"&model=product.product&view_type=form&id={variant.id}"
        )

    def _variant_list_url(self):
        return (
            f"action={self.act_variants}&menu_id={self.menu_variants}&active_id={self.polo.id}"
            "&model=product.product&view_type=list"
        )

    def _order_url(self):
        return f"action={self.act_orders}&menu_id={self.menu_orders}&model=sale.order&view_type=form&id={self.order.id}"

    @staticmethod
    def _new_line_js():
        """Adaugă o linie pe ofertă și caută „Tricou” în câmpul „Variantă produs”.

        Se caută pe variantă, nu pe coloana „Produs”: aceasta nu se poate folosi cu puntea
        de vânzări (domeniul variantei ajunge și pe produs).
        """
        return (
            "async () => {"
            + SHOW_COLUMN_JS
            + """
            await showColumn('.o_field_widget[name=order_line]', 'product_id');
            document.querySelector('.o_field_x2many_list_row_add button').click();
            await sleep(1200);
            const input = document.querySelector(".o_selected_row div[name='product_id'] input, "
                + ".o_selected_row div[name='product_id'] textarea");
            input.focus();
            input.click();
            input.value = 'Tricou';
            input.dispatchEvent(new Event('input', {bubbles: true}));
            await sleep(1800);
        }"""
        )

    def _shots(self):
        return [
            {
                "url": self._variant_url(self.variant_xl),
                "name": "01_varianta_bife.png",
                "wait": ".o_form_view",
                "timeout": 60000,
                "eval": OUTLINE_JS % "['variant_sale_ok', 'variant_purchase_ok']",
            },
            {
                "url": self._variant_list_url(),
                "name": "02_lista_variante.png",
                "wait": ".o_list_view",
                "eval": SHOW_COLUMNS,
                "highlight": ["th[data-name='variant_sale_ok']", "th[data-name='variant_purchase_ok']"],
            },
            {
                "url": self._variant_list_url(),
                "name": "03_filtru_retrase.png",
                "wait": ".o_list_view",
                "eval": {
                    lang: """async () => {
                        const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
                        document.querySelector('.o_searchview_facet .o_facet_remove').click();
                        await sleep(800);
                        document.querySelector('.o_searchview_dropdown_toggler').click();
                        await sleep(800);
                        [...document.querySelectorAll('.o_filter_menu .o-dropdown-item')]
                            .find((e) => e.textContent.trim() === '{label}').click();
                        await sleep(800);
                    }""".replace("{label}", label)
                    for lang, label in (("ro_RO", "Retrase din vânzare"), ("en_US", "Retired from Sales"))
                },
                "highlight": [".o_filter_menu .o-dropdown-item.selected", ".o_searchview_facet"],
            },
            {
                "url": f"action={self.act_templates}&menu_id={self.menu_templates}"
                f"&model=product.template&view_type=form&id={self.hoodie.id}",
                "name": "04_produs_debifat.png",
                "wait": ".o_form_view",
                "eval": OUTLINE_JS % "['sale_ok', 'purchase_ok']",
            },
            {
                "url": self._order_url(),
                "name": "05_cautare_in_comanda.png",
                "wait": ".o_form_view",
                "eval": self._new_line_js(),
                "highlight": [".o-autocomplete--dropdown-menu"],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), hide_systray=True, lang="en_US")

    # ------------------------------------------------------------------
    def _gif_steps(self):
        return [
            {"goto": self._variant_url(self.variant_xl), "wait": ".o_form_view", "timeout": 60000},
            {"caption": "Size XL leaves the collection", "move": "div[name='variant_sale_ok']", "hold": 1500},
            {"caption": "Untick the box on this variant only", "click": "div[name='variant_sale_ok'] input"},
            {"click": ".o_form_button_save", "hold": 1800},
            {
                "caption": "Now prepare a quotation",
                "goto": self._order_url(),
                "wait": ".o_field_widget[name=order_line]",
                "hold": 800,
            },
            {"eval": self._new_line_js(), "hold": 800},
            {"caption": "XL is gone, the other sizes are still sold", "move": ".o-autocomplete--dropdown-menu"},
            {"hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.variant_xl.variant_sale_ok = True
        self.env.flush_all()
        self.capture_gif(self._gif_steps(), lang="en_US")
