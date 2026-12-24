# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Politica de parole" — generate în timpul testelor: în RO pentru
# fișă și în EN (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo EN.
#
# Seed: regulile pornite în Setări; „Maria Popescu" (Delta Construct) cu contul blocat după
# 5 parole greșite; „Ana Ionescu" cu contul în regulă; „Radu Marin" cu parola schimbată acum
# 120 de zile (expirată la 90).
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_password_policy,deltatech_doc_screenshots \
#       --test-tags=/deltatech_password_policy:TestPasswordPolicyScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import unittest
from datetime import timedelta
from unittest.mock import patch

from odoo import Command, fields
from odoo.tests import new_test_user, tagged
from odoo.tools import SQL

from odoo.addons.deltatech_password_policy.models.res_config_settings import DEFAULT_BLOCKED_PASSWORDS, PARAM

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

SCROLL_TO = """() => {
    const box = document.getElementById('%s');
    if (box) { box.scrollIntoView({block: 'center'}); }
}"""

# the value is committed by Owl on input/change events
FILL_PASSWORD = """async () => {
    const fill = (name, value) => {
        const input = document.querySelector(`div[name='${name}'] input`);
        if (!input) { return; }
        input.value = value;
        input.dispatchEvent(new Event('input', {bubbles: true}));
        input.dispatchEvent(new Event('change', {bubbles: true}));
    };
    fill('new_password', '%(password)s');
    fill('confirm_password', '%(confirm)s');
    await new Promise((resolve) => setTimeout(resolve, 400));
    if (%(submit)s) {
        document.querySelector("button[name='change_password']").click();
    }
}"""

# login on the login page of another account, in the browser of the screenshot session
LOGIN_AS = """async () => {
    document.querySelector("input[name='login']").value = '%(login)s';
    document.querySelector("input[name='password']").value = '%(password)s';
    document.querySelector("form.oe_login_form button[type='submit']").click();
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPasswordPolicyScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_password_policy"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        env = cls.env
        cls.activate_ro_lang()
        cls.force_light_theme()
        icp = env["ir.config_parameter"].sudo()
        for key, value in {
            "min_upper": 1,
            "min_lower": 0,
            "min_digit": 2,
            "min_special": 1,
            "expire_days": 90,
            "history": 3,
            "lock_attempts": 5,
            "lock_minutes": 15,
        }.items():
            icp.set_param(PARAM % key, str(value))
        icp.set_param(PARAM % "forbid_personal", "True")
        icp.set_param(PARAM % "block_common", "True")
        icp.set_param(PARAM % "blocked_list", "\n".join(DEFAULT_BLOCKED_PASSWORDS))

        company = env["res.company"].create({"name": "Delta Construct"})
        cls.maria = cls._create_user("Maria Popescu", "maria.popescu@example.com", company)
        cls.ana = cls._create_user("Ana Ionescu", "ana.ionescu@example.com", company)
        cls.radu = cls._create_user("Radu Marin", "radu.marin@example.com", company)
        now = fields.Datetime.now()
        env.cr.execute(
            SQL(
                "UPDATE res_users SET password_failed_count = 5, password_lock_date = %s, "
                "password_write_date = %s WHERE id = %s",
                now - timedelta(minutes=3),
                now - timedelta(days=12),
                cls.maria.id,
            )
        )
        env.cr.execute(
            SQL("UPDATE res_users SET password_write_date = %s WHERE id = %s", now - timedelta(days=5), cls.ana.id)
        )
        env.cr.execute(
            SQL("UPDATE res_users SET password_write_date = %s WHERE id = %s", now - timedelta(days=120), cls.radu.id)
        )
        env.invalidate_all()
        cls.settings_action = env.ref("base_setup.action_general_configuration")
        cls.users_action = env.ref("base.action_res_users")
        cls.own_password_action = env["ir.actions.act_window"].create(
            {"name": "Change Password", "res_model": "change.password.own", "view_mode": "form", "target": "new"}
        )

    @classmethod
    def _create_user(cls, name, login, company):
        return new_test_user(
            cls.env,
            login=login,
            name=name,
            email=login,
            groups="base.group_user",
            company_id=company.id,
            company_ids=[Command.set(company.ids)],
            password="Brick-Lane-47!",
        )

    def _settings(self, name, anchor, highlight):
        return {
            "url": f"action={self.settings_action.id}",
            "name": name,
            "wait": f"#{anchor}",
            "timeout": 60000,
            "eval": SCROLL_TO % anchor,
            "highlight": highlight,
            "settle": 1500,
        }

    def _password_form(self, name, password, confirm="", submit=False, **extra):
        values = {"password": password, "confirm": confirm, "submit": "true" if submit else "false"}
        return {
            "url": f"action={self.own_password_action.id}&model=change.password.own&view_type=form",
            "name": name,
            "wait": "div[name='new_password']",
            "eval": FILL_PASSWORD % values,
            "eval_wait": 2500 if submit else 800,
            "highlight": ".o_password_meter_container",
            **extra,
        }

    def _user_form(self, user, name, highlight):
        return {
            "url": f"action={self.users_action.id}&id={user.id}&model=res.users&view_type=form",
            "name": name,
            "wait": ".o_form_view",
            "eval": "document.querySelector(\".nav-link[name='page_security']\")?.click()",
            "eval_wait": 1200,
            "highlight": highlight,
            "settle": 1500,
        }

    def _shots(self):
        # the expired password login logs the browser out: it stays the last shot
        return [
            self._settings(
                "01_setari_complexitate.png", "deltatech_password_complexity", "#deltatech_password_complexity"
            ),
            self._settings(
                "02_setari_parole_uzuale.png",
                "deltatech_password_block_common",
                ["#deltatech_password_forbid_personal", "#deltatech_password_block_common"],
            ),
            self._settings(
                "03_setari_expirare_blocare.png",
                "deltatech_password_lockout",
                ["#deltatech_password_expiry", "#deltatech_password_lockout"],
            ),
            self._password_form("04_schimbare_parola_slaba.png", "brick lane forty seven"),
            self._password_form("05_schimbare_parola_puternica.png", "Brick-Lane-2026!"),
            self._password_form(
                "06_parola_refuzata.png", "secretadmin", "secretadmin", submit=True, highlight=".o_error_dialog"
            ),
            {
                "path": "/web/login",
                "name": "08_cont_blocat_login.png",
                "wait": "form.oe_login_form",
                "eval": LOGIN_AS % {"login": "maria.popescu@example.com", "password": "Brick-Lane-47!"},
                "eval_wait": 2500,
                "highlight": ".alert-danger",
                "hide_chatter": False,
            },
            self._user_form(self.maria, "09_utilizator_cont_blocat.png", "div[name='password_policy']"),
            {
                **self._user_form(self.ana, "10_utilizator_deblocat.png", "div[name='password_policy']"),
            },
            {
                "path": "/web/login",
                "name": "07_parola_expirata.png",
                "wait": "form.oe_login_form",
                "eval": LOGIN_AS % {"login": "radu.marin@example.com", "password": "Brick-Lane-47!"},
                "eval_wait": 3000,
                "highlight": ".alert-warning",
                "hide_chatter": False,
            },
        ]

    def _capture(self, lang):
        # the own password wizard asks the password again (identity check) before saving;
        # here the save itself is shown, with the policy refusing the password
        model = type(self.env["change.password.own"])
        original = model.change_password
        with patch.object(model, "change_password", getattr(original, "__wrapped__", original)):
            self.capture_screenshots(self._shots(), lang=lang)

    def test_capture_fise(self):
        self._capture("ro_RO")

    def test_capture_usage(self):
        self._capture("en_US")

    def _gif_steps(self):
        return [
            {
                "goto": f"action={self.settings_action.id}",
                "wait": "#deltatech_password_complexity",
                "timeout": 60000,
                "eval": SCROLL_TO % "deltatech_password_complexity",
            },
            {"caption": "The administrator sets the password rules", "hold": 2500},
            {"eval": SCROLL_TO % "deltatech_password_lockout"},
            {"caption": "Expiry, history and account lockout", "hold": 2500},
            {
                "goto": f"action={self.own_password_action.id}&model=change.password.own&view_type=form",
                "wait": "div[name='new_password']",
            },
            {"caption": "A weak password stays red", "type": "brick lane", "into": "new_password"},
            {"hold": 1200},
            {"caption": "Upper case, digits and a symbol make it strong"},
            {"type": "Brick-Lane-2026!", "into": "new_password", "clear": True, "hold": 1500},
            {
                "goto": f"action={self.users_action.id}&id={self.maria.id}&model=res.users&view_type=form",
                "wait": ".o_form_view",
            },
            {"caption": "After 5 wrong passwords the account is locked"},
            {"click": ".nav-link[name='page_security']", "hold": 1500},
            {"caption": "The administrator unlocks it with one click"},
            {"click": "button[name='action_password_unlock']", "wait_after": ".o_form_view", "hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
