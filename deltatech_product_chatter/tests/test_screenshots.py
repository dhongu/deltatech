# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturile fișei consultant (RO, static/description/).
#
# Utilizatorii capturilor sunt fictivi: „Agent Vânzări” (fără grupul modulului) și „Responsabil
# Nomenclator” (cu grup). Fiecare șterge propria notă, din interfața reală a chatter-ului.
#
# Rulare (`sale_management` nu e dependență: dă comanda de vânzare din ultima captură):
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i deltatech_product_chatter,sale_management,deltatech_doc_screenshots \
#       --test-tags=/deltatech_product_chatter:TestProductChatterScreenshots --stop-after-init
import unittest

from odoo.tests import new_test_user, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

GROUP = "deltatech_product_chatter.group_delete_product_chatter"

# deschide meniul de acțiuni al notei și, la cerere, apasă Șterge și confirmă în dialog
JS_MESSAGE_MENU = """async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const waitFor = async (selector, text) => {
        for (let i = 0; i < 50; i++) {
            const el = [...document.querySelectorAll(selector)].find(
                (e) => !text || e.textContent.includes(text)
            );
            if (el) {
                return el;
            }
            await sleep(100);
        }
        throw new Error("Lipsește " + selector);
    };
    const message = await waitFor(".o-mail-Message", "%(text)s");
    message.scrollIntoView({block: "center"});
    message.dispatchEvent(new MouseEvent("mouseenter", {bubbles: true}));
    await sleep(500);
    const icons = [...message.querySelectorAll(".o-mail-Message-actions button")];
    icons.at(-1).click();
    const remove = (await waitFor(".o-dropdown--menu [data-icon='delete']")).closest("button");
    if (%(confirm)s) {
        remove.click();
        (await waitFor(".modal-footer .btn-danger")).click();
        await sleep(2500);
    }
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProductChatterScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_product_chatter"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if "sale.order" not in cls.env:
            raise unittest.SkipTest("Capturile au nevoie de sale_management")
        cls.prepare_ro_company()  # RO Company, RON, interfața în română
        groups = "base.group_user,product.group_product_manager,sales_team.group_sale_salesman_all_leads"
        users = {}
        for login, name, extra in (
            ("agent_vanzari", "Agent Vânzări", ""),
            ("responsabil_nomenclator", "Responsabil Nomenclator", f",{GROUP}"),
        ):
            users[login] = new_test_user(
                cls.env, login=login, password=login, name=name, email=f"{login}@example.com", groups=groups + extra
            )
            cls.activate_lang("ro_RO", user=users[login])
        cls.agent = users["agent_vanzari"]
        cls.manager = users["responsabil_nomenclator"]

        cls.env["product.pricelist"].search([]).currency_id = cls.env.company.currency_id
        cls.product = cls.env["product.template"].create(
            {"name": "Cană ceramică 350 ml", "list_price": 24.0, "taxes_id": False, "supplier_taxes_id": False}
        )
        cls.agent_note = "Client Casa Verde SRL a reclamat ciobituri la lotul din septembrie"
        cls.manager_note = "De verificat ambalajul cu furnizorul"
        cls._post(cls.product, cls.agent, cls.agent_note)
        cls._post(cls.product, cls.manager, cls.manager_note)

        customer = cls.env["res.partner"].create({"name": "Casa Verde SRL"})
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": customer.id,
                "user_id": cls.agent.id,
                "order_line": [(0, 0, {"product_id": cls.product.product_variant_id.id, "product_uom_qty": 12})],
            }
        )
        cls.order_note = "Clientul cere livrare dimineața"
        cls._post(cls.order, cls.agent, cls.order_note)
        cls.env.flush_all()

    @classmethod
    def _post(cls, record, user, text):
        record.with_user(user).message_post(body=text, message_type="comment", subtype_xmlid="mail.mt_note")

    def _message_shot(self, record, action, name, text, confirm, **extra):
        action = self.env.ref(action)
        return {
            "url": f"action={action.id}&id={record.id}&model={record._name}&view_type=form",
            "name": name,
            "wait": ".o-mail-Message",
            "hide_chatter": False,
            "eval": JS_MESSAGE_MENU % {"text": text, "confirm": "true" if confirm else "false"},
            **extra,
        }

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        product_action = "sale.product_template_action"
        privilege = self.env.ref("product.res_groups_privilege_product")
        users_action = self.env.ref("base.action_res_users")
        self.capture_screenshots(
            [
                {
                    "url": f"action={users_action.id}&id={self.manager.id}&model=res.users&view_type=form",
                    "name": "01_utilizator_grup_chatter.png",
                    "click_tab": {"ro_RO": "Drepturi de acces", "en_US": "Access Rights"},
                    "highlight": [f"label[for^='field_{privilege.id}_'], label[for='field_{privilege.id}']"],
                }
            ],
            hide_systray=True,
        )
        self.capture_screenshots(
            [
                self._message_shot(
                    self.product,
                    product_action,
                    "02_actiuni_nota_produs.png",
                    self.agent_note,
                    False,
                    highlight=[".o-dropdown--menu button:has([data-icon='delete'])"],
                ),
                self._message_shot(self.product, product_action, "03_stergere_refuzata.png", self.agent_note, True),
            ],
            login=self.agent.login,
            hide_systray=True,
        )
        self.capture_screenshots(
            [self._message_shot(self.product, product_action, "04_stergere_permisa.png", self.manager_note, True)],
            login=self.manager.login,
            hide_systray=True,
        )
        self.capture_screenshots(
            [
                self._message_shot(
                    self.order,
                    "sale.action_quotations_with_onboarding",
                    "05_comanda_neafectata.png",
                    self.order_note,
                    True,
                )
            ],
            login=self.agent.login,
            hide_systray=True,
        )
        # rezultatul din capturi, verificat și în baza de date
        self.env.invalidate_all()
        self.assertIn(self.agent_note, str(self.product.message_ids.mapped("body")))
        self.assertNotIn(self.manager_note, str(self.product.message_ids.mapped("body")))
        self.assertNotIn(self.order_note, str(self.order.message_ids.mapped("body")))
