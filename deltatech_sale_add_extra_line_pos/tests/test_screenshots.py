# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
#
# Screenshots for the consultant sheet (RO) and readme/USAGE.md (EN): the extra product set on
# a product, then the POS order while the products are added, changed, removed, paid and returned.
#
# Every POS screenshot uses its own point of sale, so it starts from an empty order.
#
# Run:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i l10n_ro,deltatech_sale_add_extra_line_pos,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import io
import unittest

from odoo import Command
from odoo.tests import tagged
from odoo.tools import BinaryBytes

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

WATER = "Apă plată 0,5 l"
JUICE = "Suc de mere 1 l"
DEPOSIT = "Garanție SGR"

JS_HELPERS = """
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const wait = async (find, timeout = 30000) => {
        const start = Date.now();
        while (Date.now() - start < timeout) {
            const el = typeof find === 'string' ? document.querySelector(find) : find();
            if (el) { return el; }
            await sleep(100);
        }
        throw new Error('Not found: ' + find);
    };
    const withText = (sel, text) => () =>
        [...document.querySelectorAll(sel)].find((el) => el.textContent.includes(text));
    const line = (text) => withText('.order-container .orderline', text);
    const click = async (find) => { (await wait(find)).click(); await sleep(700); };
    // The order lines of the register react to the pointer events, not to the click alone.
    const select = async (name) => {
        const el = await wait(line(name));
        for (const type of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
            const Klass = type.startsWith('pointer') ? PointerEvent : MouseEvent;
            el.dispatchEvent(new Klass(type, {bubbles: true, cancelable: true, button: 0}));
        }
        await wait(() => line(name)()?.classList.contains('selected') || line(name)()?.querySelector('.selected'));
        await sleep(400);
    };
    // Outline the extra line without a number, which would hide its quantity or its price.
    const mark = async (name) => {
        (await wait(line(name))).style.boxShadow = 'inset 0 0 0 3px #f77f00';
    };
    const add = (name) => click(withText('.product-screen article.product', name));
    const key = (value) => click(`.numpad button[value='${value}']`);
    const openRegister = async () => {
        await wait('.open-register-btn, .product-screen article.product');
        const button = document.querySelector('.open-register-btn');
        if (button) { button.click(); }
        await wait('.product-screen article.product');
        await sleep(800);
    };
"""

# Two waters and a juice, with the deposits of both on one line.
SELL = f"""
    await openRegister();
    await add('{WATER}');
    await add('{WATER}');
    await add('{JUICE}');
"""

PAY = """
    await click('.product-screen .pay-order-button');
    await click('.paymentmethods .button.paymentmethod');
"""


def _picture(colour):
    from PIL import Image  # noqa: PLC0415

    buffer = io.BytesIO()
    Image.new("RGB", (400, 300), colour).save(buffer, format="PNG")
    return BinaryBytes(buffer.getvalue())


@tagged("-at_install", "post_install", "fise_screenshots")
class TestExtraLinePosScreenshots(AccountTestInvoicingCommon, ScreenshotCase or object):
    screenshots_module = "deltatech_sale_add_extra_line_pos"

    @classmethod
    @AccountTestInvoicingCommon.setup_country("ro")
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Magazin Demo SRL")
        env = cls.env
        company = env.company
        admin = env.ref("base.user_admin")
        admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id, "name": "Ana Popescu"})
        pos_manager = env.ref("point_of_sale.group_pos_manager")
        admin.group_ids = [Command.link(pos_manager.id)]
        env.user.sudo().group_ids = [Command.link(pos_manager.id)]

        def product(name, price, colour, taxes, **values):
            return env["product.product"].create(
                {
                    "name": name,
                    "list_price": price,
                    "type": "consu",
                    "available_in_pos": True,
                    "company_id": company.id,
                    "taxes_id": [Command.set(taxes.ids)],
                    "image_1920": _picture(colour),
                    "pos_categ_ids": [Command.set(cls.categ.ids)],
                    **values,
                }
            )

        # the register shows only the products of the flow, also on a database with demo data
        cls.categ = env["pos.category"].create({"name": "Băuturi"})
        tax = cls.company_data["default_tax_sale"]
        cls.deposit = product(DEPOSIT, 0.5, (90, 150, 90), env["account.tax"])
        cls.water = product(WATER, 3.0, (110, 170, 220), tax, extra_product_id=cls.deposit.id, extra_qty=1.0)
        cls.juice = product(JUICE, 8.0, (225, 165, 60), tax, extra_product_id=cls.deposit.id, extra_qty=1.0)

    def _open_config(self, key):
        """A point of sale with an open session, for one screenshot."""
        journal = self.env["account.journal"].create(
            {"name": f"Casa {key}", "code": f"CS{key}", "type": "cash", "company_id": self.env.company.id}
        )
        cash = self.env["pos.payment.method"].create({"name": "Numerar", "type": "cash", "journal_id": journal.id})
        config = self.env["pos.config"].create(
            {
                "name": "Magazin Centru",
                "payment_method_ids": [Command.set(cash.ids)],
                "limit_categories": True,
                "iface_available_categ_ids": [Command.set(self.categ.ids)],
            }
        )
        config.open_ui()
        config.current_session_id.set_opening_control(0, "")
        return config

    def _pos(self, name, script, highlight):
        return {
            "path": f"/pos/ui/{self._open_config(name[:2]).id}",
            "name": name,
            "wait": ".open-register-btn, .product-screen",
            "timeout": 60000,
            "eval": "async () => {" + JS_HELPERS + script + "}",
            "eval_wait": 500,
            "settle": 1000,
            "highlight": highlight,
        }

    def _shots(self):
        products = self.env.ref("point_of_sale.product_template_action_pos_product").id
        menu = self.env.ref("point_of_sale.menu_point_root").id
        return [
            {
                "url": f"action={products}&menu_id={menu}&id={self.water.product_tmpl_id.id}"
                "&model=product.template&view_type=form",
                "name": "01_configurare_produs.png",
                "wait": ".o_form_view div[name='list_price']",
                "click_tab": {"ro_RO": "Vânzări", "en_US": "Sales"},
                "highlight": ["div[name='extra_product_id']", "div[name='extra_qty']"],
                "settle": 2000,
            },
            self._pos(
                "02_adaugare_produs.png",
                f"await openRegister(); await add('{WATER}'); await mark('{DEPOSIT}');",
                [f"article.product:has-text('{WATER}')"],
            ),
            self._pos(
                "03_modificare_cantitate.png",
                SELL + f"await select('{WATER}'); await key('3'); await mark('{DEPOSIT}');",
                [".numpad button[value='3']"],
            ),
            self._pos(
                "04_stergere_linie.png",
                SELL + f"await select('{WATER}'); await key('⌫'); await key('⌫'); await mark('{DEPOSIT}');",
                [".numpad button[value='⌫']"],
            ),
            self._pos(
                "05_retur_de_pe_bon.png",
                SELL
                + PAY
                + """
                await click('.payment-screen .validation-button.next');
                await click('.feedback-screen .button.validation:not([disabled])');
                await click('.pos-leftheader .orders-button');
                await click('.pos-search-bar .filter');
                await click(() => withText('.pos-search-bar .filter ul li', 'Plătit')() ||
                    withText('.pos-search-bar .filter ul li', 'Paid')());
                await click('.ticket-screen .order-row');
                """
                + f"await click(line('{WATER}')); await key('1'); await mark('{DEPOSIT}');",
                [".numpad button[value='1']", ".ticket-screen .subpads .pay-order-button"],
            ),
            self._pos("06_plata.png", SELL + PAY, [".payment-screen .validation-button.next"]),
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1280, 720), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), viewport=(1280, 720), hide_systray=True, lang="en_US")

    def _gif_steps(self):
        price = ".order-container .orderline:has-text('%s') .price"
        water = f"article.product:has-text('{WATER}')"
        juice = f"article.product:has-text('{JUICE}')"
        deposit = price % DEPOSIT
        return [
            {
                "path": f"/pos/ui/{self._open_config('10').id}",
                "wait": ".open-register-btn, .product-screen",
                "timeout": 60000,
            },
            {"click": ".open-register-btn", "wait_after": ".product-screen article.product"},
            {"caption": "The cashier adds a bottle of water", "click": water, "wait_after": deposit, "hold": 1200},
            {"caption": "The deposit is added by itself", "move": deposit, "hold": 2200},
            {"caption": "One more bottle, one more deposit", "click": water, "hold": 1200},
            {"move": deposit, "hold": 1800},
            {"caption": "Other products share the same deposit line", "click": juice, "hold": 1200},
            {"move": deposit, "hold": 2200},
            {
                "caption": "The customer pays the right total",
                "click": ".product-screen .pay-order-button",
                "wait_after": ".payment-screen",
                "hold": 2200,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # deltatech has only the EN page on the Apps Store: static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US")
