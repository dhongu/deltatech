from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessDenied, UserError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools import SQL

from odoo.addons.deltatech_password_policy.models.res_config_settings import DEFAULT_BLOCKED_PASSWORDS, PARAM


def reset_policy(env):
    """Start every test from the defaults, whatever the database has."""
    for key in POLICY_KEYS:
        env["ir.config_parameter"].sudo().set_param(PARAM % key, False)


POLICY_KEYS = (
    "min_upper",
    "min_lower",
    "min_digit",
    "min_special",
    "forbid_personal",
    "block_common",
    "blocked_list",
    "expire_days",
    "history",
    "lock_attempts",
    "lock_minutes",
)


class PasswordPolicyCommon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        reset_policy(cls.env)
        cls.icp = cls.env["ir.config_parameter"].sudo()
        cls.company = cls.env["res.company"].create({"name": "Delta Construct"})
        cls.user = new_test_user(
            cls.env,
            login="maria.popescu@example.com",
            name="Maria Popescu",
            email="maria.popescu@example.com",
            groups="base.group_user",
            company_id=cls.company.id,
            company_ids=[(6, 0, cls.company.ids)],
            password="Initial-Pass-01",
        )

    def set_policy(self, **values):
        for key, value in values.items():
            # stored as the settings form stores them: booleans removed when off, integers as text
            self.icp.set_param(PARAM % key, value if isinstance(value, bool) else str(value))

    def set_password(self, password, user=None):
        (user or self.user).password = password
        self.env.flush_all()

    def login(self, password, login=None):
        try:
            return self.env["res.users"].authenticate(
                self.env.cr.dbname,
                {"login": login or self.user.login, "password": password, "type": "password"},
                {"interactive": False},
            )
        finally:
            # _login works in its own cursors: drop what this environment has cached
            self.env.invalidate_all()


@tagged("post_install", "-at_install")
class TestPasswordComplexity(PasswordPolicyCommon):
    def test_ca1_defaults_change_nothing(self):
        """CA1: with the default settings a password equal to the login is accepted."""
        user = new_test_user(self.env, login="lowercase", groups="base.group_user", password="lowercase")
        self.set_password("lowercase", user)

    def test_ca2_upper_and_digits(self):
        """CA2: missing upper case letters and digits are both reported."""
        self.set_policy(min_upper=1, min_digit=2)
        with self.assertRaises(UserError) as error:
            self.set_password("secretword")
        message = str(error.exception)
        self.assertIn("upper case letters", message)
        self.assertIn("digits", message)
        self.set_password("Secretword42")

    def test_ca3_special_and_diacritics(self):
        """CA3: special characters are required; letters with diacritics count as letters."""
        self.set_policy(min_special=1)
        with self.assertRaises(UserError):
            self.set_password("Secretword42")
        self.set_password("Secretword42!")
        self.set_policy(min_special=0, min_upper=1, min_lower=1)
        with self.assertRaises(UserError):
            self.set_password("ș12345678")
        self.set_password("Șarpe12345")
        counts = self.env["res.users"]._password_count_classes("Șă1!")
        self.assertEqual(counts, {"upper": 1, "lower": 1, "digit": 1, "special": 1})

    def test_ca4_personal_data(self):
        """CA4: login, name, e-mail and company name are refused."""
        self.set_policy(forbid_personal=True)
        for password in ("Popescu2026!", "xMARIA.popescu@example.com", "Construct#2026"):
            with self.subTest(password=password), self.assertRaises(UserError):
                self.set_password(password)
        self.set_password("Blue-Horse-91")

    def test_ca5_common_passwords(self):
        """CA5: turning the option on fills the list; common passwords are refused."""
        settings = self.env["res.config.settings"].create({})
        settings.password_block_common = True
        settings._onchange_password_block_common()
        self.assertEqual(settings.password_blocked_list.split(), DEFAULT_BLOCKED_PASSWORDS)
        settings.execute()
        for password in ("Parola123!", "Qwerty2026"):
            with self.subTest(password=password), self.assertRaises(UserError):
                self.set_password(password)
        self.set_password("Blue-Horse-91")

    def test_ca6_settings_saved(self):
        """CA6: every setting is kept after saving."""
        values = {
            "password_min_upper": 1,
            "password_min_lower": 2,
            "password_min_digit": 3,
            "password_min_special": 4,
            "password_forbid_personal": True,
            "password_block_common": True,
            "password_blocked_list": "alpha\nbeta",
            "password_expire_days": 90,
            "password_history": 5,
            "password_lock_attempts": 6,
            "password_lock_minutes": 30,
        }
        self.env["res.config.settings"].create(values).execute()
        settings = self.env["res.config.settings"].create({})
        for name, value in values.items():
            self.assertEqual(settings[name], value, name)
        self.assertEqual(
            self.env["res.users"].get_password_policy(),
            {"minlength": int(self.icp.get_param("auth_password_policy.minlength", 0))}
            | {"min_upper": 1, "min_lower": 2, "min_digit": 3, "min_special": 4},
        )

    def test_ca6_settings_view(self):
        """CA6: the settings form shows the password policy block."""
        arch = self.env["res.config.settings"].get_views([(False, "form")])["views"]["form"]["arch"]
        for name in (
            "password_min_upper",
            "password_forbid_personal",
            "password_blocked_list",
            "password_expire_days",
            "password_history",
            "password_lock_attempts",
            "password_lock_minutes",
        ):
            self.assertIn(f'name="{name}"', arch)

    def test_ca8_history(self):
        """CA8: the last 2 passwords cannot be reused, an older one can."""
        self.set_policy(history=2)
        self.set_password("Password-A-1")
        self.set_password("Password-B-2")
        for password in ("Password-A-1", "Password-B-2"):
            with self.subTest(password=password), self.assertRaises(UserError):
                self.set_password(password)
        self.set_password("Password-C-3")
        self.set_password("Password-A-1")

    def test_ca10_write_date(self):
        """CA10: the date of the last password change is kept on the user."""
        self.env.cr.execute(SQL("UPDATE res_users SET password_write_date = '2020-01-01' WHERE id = %s", self.user.id))
        self.user.invalidate_recordset(["password_write_date"])
        self.set_password("Another-Pass-77")
        self.assertGreater(self.user.password_write_date, fields.Datetime.now() - timedelta(minutes=5))


@tagged("post_install", "-at_install")
class TestPasswordLockout(PasswordPolicyCommon):
    def setUp(self):
        super().setUp()
        # _login opens its own cursors: serve them from the test cursor
        self.registry.enter_test_mode(self.cr)
        self.addCleanup(self.registry.leave_test_mode)
        self.set_policy(lock_attempts=3, lock_minutes=15)

    def fail(self, times):
        # not assertRaises: it rolls back a savepoint, and with it the counter written by the login
        for _i in range(times):
            try:
                self.login("wrong-password")
            except AccessDenied:
                continue
            self.fail_test("A wrong password was accepted")

    def fail_test(self, message):
        raise AssertionError(message)

    def test_ca11_lock_after_attempts(self):
        """CA11: after 3 wrong passwords even the right one is refused."""
        self.fail(3)
        self.assertTrue(self.user.password_locked)
        self.assertTrue(self.user.password_lock_date)
        with self.assertRaises(AccessDenied) as error:
            self.login("Initial-Pass-01")
        self.assertIn("locked", str(error.exception))

    def test_ca12_lock_duration(self):
        """CA12: the lock ends after the duration; with 0 it stays."""
        self.fail(3)
        later = fields.Datetime.now() + timedelta(minutes=16)
        with patch("odoo.fields.Datetime.now", return_value=later):
            self.user.invalidate_recordset(["password_locked"])
            self.assertFalse(self.user.password_locked)
            self.login("Initial-Pass-01")
        self.assertFalse(self.user.password_lock_date)
        self.fail(3)
        self.set_policy(lock_minutes=0)
        with patch("odoo.fields.Datetime.now", return_value=later + timedelta(days=30)):
            self.user.invalidate_recordset(["password_locked"])
            self.assertTrue(self.user.password_locked)

    def test_ca13_unlock(self):
        """CA13: the Unlock button, a successful login and a new password reset the counter."""
        self.fail(3)
        self.user.action_password_unlock()
        self.assertFalse(self.user.password_locked)
        self.assertEqual(self.user.password_failed_count, 0)
        self.login("Initial-Pass-01")

        self.fail(2)
        self.assertEqual(self.user.password_failed_count, 2)
        self.login("Initial-Pass-01")
        self.assertEqual(self.user.password_failed_count, 0)

        self.fail(3)
        self.set_password("Brand-New-Pass-5")
        self.assertFalse(self.user.password_locked)
        self.login("Brand-New-Pass-5")

    def test_ca14_hidden_from_non_admin(self):
        """CA14: a user without administrator rights does not see the lock fields nor unlock."""
        visible = self.env["res.users"].with_user(self.user).fields_get()
        for name in ("password_failed_count", "password_lock_date", "password_locked", "password_write_date"):
            self.assertNotIn(name, visible)
        with self.assertRaises(UserError):
            self.user.with_user(self.user).action_password_unlock()


@tagged("post_install", "-at_install")
class TestPasswordExpiry(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        reset_policy(cls.env)
        cls.env["ir.config_parameter"].sudo().set_param(PARAM % "expire_days", "30")
        cls.user = new_test_user(cls.env, login="expiry_user", groups="base.group_user", password="Expiry-Pass-01")

    def set_changed_days_ago(self, days):
        self.env.cr.execute(
            SQL(
                "UPDATE res_users SET password_write_date = %s WHERE id = %s",
                fields.Datetime.now() - timedelta(days=days),
                self.user.id,
            )
        )
        self.user.invalidate_recordset(["password_write_date", "password_expired"])

    def post_login(self):
        self.url_open("/web/session/logout")
        csrf_token = self.url_open("/web/login").text.split('name="csrf_token" value="')[1].split('"')[0]
        return self.url_open(
            "/web/login",
            data={"login": "expiry_user", "password": "Expiry-Pass-01", "csrf_token": csrf_token},
            allow_redirects=False,
        )

    def test_ca9_expired_password_redirects(self):
        """CA9: an expired password sends the user to the reset page, not logged in."""
        self.set_changed_days_ago(31)
        response = self.post_login()
        self.assertEqual(response.status_code, 303)
        location = response.headers["Location"]
        self.assertIn("/web/reset_password", location)
        self.assertIn("token=", location)
        page = self.url_open(location)
        self.assertIn("Your password has expired", page.text)
        self.assertNotIn("o_web_client", self.url_open("/odoo").text)

    def test_ca9_valid_password_logs_in(self):
        """CA9: a password changed 29 days ago logs in normally."""
        self.set_changed_days_ago(29)
        response = self.post_login()
        self.assertEqual(response.status_code, 303)
        self.assertNotIn("/web/reset_password", response.headers["Location"])
