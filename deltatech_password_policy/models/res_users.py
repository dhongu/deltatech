import logging
import re
from datetime import timedelta

from odoo import SUPERUSER_ID, api, fields, models
from odoo.exceptions import AccessDenied, UserError
from odoo.tools import SQL, str2bool

from .res_config_settings import PARAM

_logger = logging.getLogger(__name__)

# words shorter than this are not considered personal data (e.g. "SRL", "Ion")
PERSONAL_WORD_MIN_LENGTH = 4
DEFAULT_LOCK_MINUTES = 15


class ResUsers(models.Model):
    _inherit = "res.users"

    password_write_date = fields.Datetime("Password Changed On", readonly=True, copy=False, groups="base.group_system")
    password_failed_count = fields.Integer(
        "Failed Login Attempts", readonly=True, copy=False, groups="base.group_system"
    )
    password_lock_date = fields.Datetime("Locked On", readonly=True, copy=False, groups="base.group_system")
    password_locked = fields.Boolean("Account Locked", compute="_compute_password_locked", groups="base.group_system")
    password_expired = fields.Boolean(
        "Password Expired", compute="_compute_password_expired", groups="base.group_system"
    )

    def init(self):
        res = super().init()
        self.env.cr.execute(
            SQL(
                """
                CREATE TABLE IF NOT EXISTS deltatech_password_history (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES res_users(id) ON DELETE CASCADE,
                    password VARCHAR NOT NULL,
                    create_date TIMESTAMP NOT NULL DEFAULT (now() at time zone 'UTC')
                );
                CREATE INDEX IF NOT EXISTS deltatech_password_history_user_id_idx
                    ON deltatech_password_history (user_id);
                """
            )
        )
        return res

    # ------------------------------------------------------------------
    # configuration
    # ------------------------------------------------------------------
    @api.model
    def _password_policy_params(self):
        icp = self.env["ir.config_parameter"].sudo()

        def get_int(key, default=0):
            try:
                return max(0, int(icp.get_param(PARAM % key) or default))
            except (TypeError, ValueError):
                return default

        def get_bool(key):
            return str2bool(icp.get_param(PARAM % key) or "", False)

        return {
            "min_upper": get_int("min_upper"),
            "min_lower": get_int("min_lower"),
            "min_digit": get_int("min_digit"),
            "min_special": get_int("min_special"),
            "forbid_personal": get_bool("forbid_personal"),
            "block_common": get_bool("block_common"),
            "blocked_list": icp.get_param(PARAM % "blocked_list") or "",
            "expire_days": get_int("expire_days"),
            "history": get_int("history"),
            "lock_attempts": get_int("lock_attempts"),
            "lock_minutes": get_int("lock_minutes", DEFAULT_LOCK_MINUTES),
        }

    @api.model
    def get_password_policy(self):
        policy = super().get_password_policy()
        params = self._password_policy_params()
        policy.update({key: params[key] for key in ("min_upper", "min_lower", "min_digit", "min_special")})
        return policy

    # ------------------------------------------------------------------
    # complexity
    # ------------------------------------------------------------------
    @staticmethod
    def _password_count_classes(password):
        return {
            "upper": sum(1 for char in password if char.isupper()),
            "lower": sum(1 for char in password if char.islower()),
            "digit": sum(1 for char in password if char.isdigit()),
            "special": sum(1 for char in password if not char.isalnum()),
        }

    def _password_personal_words(self):
        self.ensure_one()
        words = set()
        login = (self.login or "").lower()
        if login:
            words.add(login)
            words.add(login.split("@")[0])
        email = (self.email or "").lower()
        if email:
            words.add(email.split("@")[0])
        for text in (self.name, self.company_id.name):
            words.update(re.split(r"[\W_]+", (text or "").lower()))
        return {word for word in words if len(word) >= PERSONAL_WORD_MIN_LENGTH}

    @staticmethod
    def _password_common_key(password):
        """Password reduced for the common list: lower case, digits and symbols at the end removed."""
        return re.sub(r"[\W\d_]+$", "", password.lower()) or password.lower()

    def _password_history_hashes(self, limit):
        self.ensure_one()
        self.env.cr.execute(
            SQL(
                "SELECT password FROM deltatech_password_history WHERE user_id = %s ORDER BY id DESC LIMIT %s",
                self.id,
                limit,
            )
        )
        hashes = [row[0] for row in self.env.cr.fetchall()]
        self.env.cr.execute(SQL("SELECT COALESCE(password, '') FROM res_users WHERE id = %s", self.id))
        current = self.env.cr.fetchone()
        if current and current[0] and current[0] not in hashes:
            # the password set before the history was kept counts as the last one
            hashes = [current[0], *hashes][:limit]
        return hashes

    def _check_password_complexity(self, password):
        """Return the list of rules broken by ``password`` for this user."""
        self.ensure_one()
        params = self._password_policy_params()
        failures = []
        counts = self._password_count_classes(password)
        if counts["upper"] < params["min_upper"]:
            failures.append(
                self.env._(
                    "Upper case letters: at least %(minimum)d required, %(count)d found.",
                    minimum=params["min_upper"],
                    count=counts["upper"],
                )
            )
        if counts["lower"] < params["min_lower"]:
            failures.append(
                self.env._(
                    "Lower case letters: at least %(minimum)d required, %(count)d found.",
                    minimum=params["min_lower"],
                    count=counts["lower"],
                )
            )
        if counts["digit"] < params["min_digit"]:
            failures.append(
                self.env._(
                    "Digits: at least %(minimum)d required, %(count)d found.",
                    minimum=params["min_digit"],
                    count=counts["digit"],
                )
            )
        if counts["special"] < params["min_special"]:
            failures.append(
                self.env._(
                    "Special characters (neither letters nor digits): at least %(minimum)d required, %(count)d found.",
                    minimum=params["min_special"],
                    count=counts["special"],
                )
            )

        lowered = password.lower()
        if params["forbid_personal"] and any(word in lowered for word in self._password_personal_words()):
            failures.append(
                self.env._("Your password must not contain your login, your name, your e-mail or your company name.")
            )

        if params["block_common"] and params["blocked_list"]:
            blocked = {line.strip().lower() for line in params["blocked_list"].splitlines() if line.strip()}
            if lowered in blocked or self._password_common_key(password) in blocked:
                failures.append(self.env._("This password is too common, please choose another one."))

        if params["history"] and self.id:
            ctx = self._crypt_context()
            for hashed in self._password_history_hashes(params["history"]):
                try:
                    if ctx.verify(password, hashed):
                        failures.append(
                            self.env._(
                                "Your password must be different from your last %(count)d passwords.",
                                count=params["history"],
                            )
                        )
                        break
                except ValueError:
                    # hash in a format the crypt context does not know
                    continue
        return failures

    def _set_password(self):
        # the plain password is only in cache: super() invalidates it
        users = self.filtered("password")
        failures = []
        for user in users:
            failures += user._check_password_complexity(user.password)
        if failures:
            raise UserError("\n\n".join(dict.fromkeys(failures)))
        super()._set_password()
        if not users:
            return
        self.env.cr.execute(
            SQL(
                """
                UPDATE res_users
                   SET password_write_date = now() at time zone 'UTC',
                       password_failed_count = 0,
                       password_lock_date = NULL
                 WHERE id IN %s
                """,
                tuple(users.ids),
            )
        )
        users.invalidate_recordset(
            [
                "password_write_date",
                "password_failed_count",
                "password_lock_date",
                "password_locked",
                "password_expired",
            ]
        )
        users._password_history_add()

    def _password_history_add(self):
        history = self._password_policy_params()["history"]
        for user in self:
            self.env.cr.execute(
                SQL(
                    """
                    INSERT INTO deltatech_password_history (user_id, password)
                    SELECT id, password FROM res_users WHERE id = %(uid)s AND password IS NOT NULL
                    """,
                    uid=user.id,
                )
            )
            # keep only what the policy needs (at least one, the current password)
            self.env.cr.execute(
                SQL(
                    """
                    DELETE FROM deltatech_password_history
                     WHERE user_id = %(uid)s
                       AND id NOT IN (
                           SELECT id FROM deltatech_password_history
                            WHERE user_id = %(uid)s ORDER BY id DESC LIMIT %(keep)s)
                    """,
                    uid=user.id,
                    keep=max(history, 1),
                )
            )

    # ------------------------------------------------------------------
    # expiry
    # ------------------------------------------------------------------
    @api.depends("password_write_date")
    def _compute_password_expired(self):
        days = self._password_policy_params()["expire_days"]
        limit = fields.Datetime.now() - timedelta(days=days)
        for user in self:
            user.password_expired = bool(days and user.password_write_date and user.password_write_date < limit)

    def _password_expire_redirect_url(self):
        """Prepare a reset token and return the URL of the page where the user sets a new password."""
        self.ensure_one()
        partner = self.sudo().partner_id
        partner.signup_prepare(signup_type="reset")
        return partner._get_signup_url_for_action()[partner.id]

    # ------------------------------------------------------------------
    # lockout
    # ------------------------------------------------------------------
    @api.depends("password_lock_date")
    def _compute_password_locked(self):
        minutes = self._password_policy_params()["lock_minutes"]
        now = fields.Datetime.now()
        for user in self:
            lock_date = user.password_lock_date
            user.password_locked = bool(lock_date and (not minutes or lock_date + timedelta(minutes=minutes) > now))

    def action_password_unlock(self):
        if not self.env.user.has_group("base.group_system"):
            raise UserError(self.env._("Only administrators can unlock accounts."))
        self.sudo()._password_reset_failures()
        return True

    def _password_reset_failures(self):
        self.env.cr.execute(
            SQL(
                "UPDATE res_users SET password_failed_count = 0, password_lock_date = NULL WHERE id IN %s",
                tuple(self.ids),
            )
        )
        self.invalidate_recordset(["password_failed_count", "password_lock_date", "password_locked"])

    def _password_register_failure(self, lock_attempts, restart=False):
        """Count a wrong password. Called by ``_login`` in its own cursor: the login cursor is rolled back.

        :param restart: the previous lock expired, counting starts again from zero
        """
        self.ensure_one()
        self.env.cr.execute(
            SQL(
                """
                WITH counted AS (
                    SELECT id,
                           CASE WHEN %(restart)s THEN 1 ELSE COALESCE(password_failed_count, 0) + 1 END
                               AS failed,
                           CASE WHEN %(restart)s THEN NULL ELSE password_lock_date END AS lock_date
                      FROM res_users
                     WHERE id = %(uid)s
                )
                UPDATE res_users
                   SET password_failed_count = counted.failed,
                       password_lock_date = CASE
                           WHEN counted.lock_date IS NULL AND counted.failed >= %(attempts)s
                           THEN now() at time zone 'UTC'
                           ELSE counted.lock_date END
                  FROM counted
                 WHERE res_users.id = counted.id
             RETURNING res_users.password_failed_count
                """,
                attempts=lock_attempts,
                uid=self.id,
                restart=restart,
            )
        )
        row = self.env.cr.fetchone()
        self.invalidate_recordset(["password_failed_count", "password_lock_date", "password_locked"])
        if row and row[0] >= lock_attempts:
            _logger.info("Account %s locked after %s failed login attempts", self.login, row[0])

    @classmethod
    def _login(cls, db, credential, user_agent_env):
        login = credential.get("login")
        lock_attempts = 0
        user_id = False
        restart = False
        if credential.get("type", "password") == "password" and login:
            # the standard _login works in its own cursor, the lock check needs one too
            with cls.pool.cursor() as cr:
                users = api.Environment(cr, SUPERUSER_ID, {})[cls._name]
                lock_attempts = users._password_policy_params()["lock_attempts"]
                if lock_attempts:
                    user = users.search(users._get_login_domain(login), order=users._get_login_order(), limit=1)
                    if user.password_locked:
                        _logger.info("Login refused for locked account %s", user.login)
                        raise AccessDenied(
                            users.with_context(lang=user.lang).env._(
                                "Your account is locked after too many failed login attempts. "
                                "Try again later, reset your password or contact your administrator."
                            )
                        )
                    user_id = user.id
                    # a lock that expired: counting starts again
                    restart = bool(user.password_lock_date)
        try:
            auth_info = super()._login(db, credential, user_agent_env)
        except AccessDenied:
            if user_id:
                with cls.pool.cursor() as cr:
                    user = api.Environment(cr, SUPERUSER_ID, {})[cls._name].browse(user_id)
                    user._password_register_failure(lock_attempts, restart=restart)
            raise
        if user_id:
            with cls.pool.cursor() as cr:
                user = api.Environment(cr, SUPERUSER_ID, {})[cls._name].browse(user_id)
                if user.password_failed_count or user.password_lock_date:
                    user._password_reset_failures()
        return auth_info
