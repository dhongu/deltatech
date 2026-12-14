from odoo import api, fields, models

PARAM = "deltatech_password_policy.%s"

# The most used passwords (EN lists published after leaks) and their Romanian equivalents.
# Compared case-insensitively, also with digits and symbols stripped from the end.
DEFAULT_BLOCKED_PASSWORDS = """
password
parola
passw0rd
qwerty
qwertyuiop
azerty
asdfgh
asdfghjkl
zxcvbn
123456
1234567890
654321
111111
000000
abc123
iloveyou
welcome
admin
administrator
root
letmein
monkey
dragon
master
sunshine
football
baseball
shadow
superman
princess
trustno1
secret
changeme
default
login
test
guest
user
odoo
romania
bucuresti
iubire
iubirea
iloveu
teiubesc
dumnezeu
fotbal
steaua
dinamo
rapid
parolamea
parolanoua
schimba
""".split()


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    password_min_upper = fields.Integer(
        "Minimum Upper Case Letters",
        config_parameter=PARAM % "min_upper",
        help="Minimum number of upper case letters, set to 0 to disable.",
    )
    password_min_lower = fields.Integer(
        "Minimum Lower Case Letters",
        config_parameter=PARAM % "min_lower",
        help="Minimum number of lower case letters, set to 0 to disable.",
    )
    password_min_digit = fields.Integer(
        "Minimum Digits",
        config_parameter=PARAM % "min_digit",
        help="Minimum number of digits, set to 0 to disable.",
    )
    password_min_special = fields.Integer(
        "Minimum Special Characters",
        config_parameter=PARAM % "min_special",
        help="Minimum number of characters that are neither letters nor digits (space included), set to 0 to disable.",
    )
    password_forbid_personal = fields.Boolean(
        "Forbid Personal Data",
        config_parameter=PARAM % "forbid_personal",
        help="The password may not contain the login, a word of the user's name, the e-mail name "
        "or a word of the company name (words of at least 4 characters, case ignored).",
    )
    password_block_common = fields.Boolean(
        "Block Common Passwords",
        config_parameter=PARAM % "block_common",
        help="The password may not be one of the listed passwords, case ignored, "
        "also when digits or symbols are added at the end.",
    )
    password_blocked_list = fields.Text(
        "Common Passwords",
        help="One password per line.",
    )
    password_expire_days = fields.Integer(
        "Password Expires After (Days)",
        config_parameter=PARAM % "expire_days",
        help="After this number of days from the last change, the user must set a new password "
        "at login. Set to 0 to disable.",
    )
    password_history = fields.Integer(
        "Remember Last Passwords",
        config_parameter=PARAM % "history",
        help="The new password must differ from the last passwords of the user. Set to 0 to disable.",
    )
    password_lock_attempts = fields.Integer(
        "Lock Account After Failed Attempts",
        config_parameter=PARAM % "lock_attempts",
        help="Number of wrong passwords in a row after which the account is locked. Set to 0 to disable.",
    )
    password_lock_minutes = fields.Integer(
        "Lock Duration (Minutes)",
        config_parameter=PARAM % "lock_minutes",
        default=15,
        help="Set to 0 to keep the account locked until an administrator unlocks it or the user resets the password.",
    )

    @api.onchange(
        "password_min_upper",
        "password_min_lower",
        "password_min_digit",
        "password_min_special",
        "password_expire_days",
        "password_history",
        "password_lock_attempts",
        "password_lock_minutes",
    )
    def _onchange_password_policy_naturals(self):
        for name in (
            "password_min_upper",
            "password_min_lower",
            "password_min_digit",
            "password_min_special",
            "password_expire_days",
            "password_history",
            "password_lock_attempts",
            "password_lock_minutes",
        ):
            self[name] = max(0, self[name] or 0)

    @api.onchange("password_block_common")
    def _onchange_password_block_common(self):
        if self.password_block_common and not (self.password_blocked_list or "").strip():
            self.password_blocked_list = "\n".join(DEFAULT_BLOCKED_PASSWORDS)

    @api.model
    def get_values(self):
        res = super().get_values()
        res["password_blocked_list"] = self.env["ir.config_parameter"].sudo().get_param(PARAM % "blocked_list") or ""
        return res

    def set_values(self):
        res = super().set_values()
        blocked = "\n".join(line.strip() for line in (self.password_blocked_list or "").splitlines() if line.strip())
        self.env["ir.config_parameter"].sudo().set_param(PARAM % "blocked_list", blocked or False)
        return res
