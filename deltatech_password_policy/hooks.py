from odoo.tools import SQL


def post_init_hook(env):
    # existing passwords count as changed today, so nobody expires right after install
    env.cr.execute(
        SQL("UPDATE res_users SET password_write_date = now() at time zone 'UTC' WHERE password_write_date IS NULL")
    )


def uninstall_hook(env):
    env.cr.execute(SQL("DROP TABLE IF EXISTS deltatech_password_history"))
