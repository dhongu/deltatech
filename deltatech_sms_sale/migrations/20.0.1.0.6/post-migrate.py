# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tools import SQL


def migrate(cr, version):
    """Turn off the SMS options left without a template by the installation.

    No SMS is sent without a template, but the settings cannot be saved. Filling in the template would
    start sending SMS, which are paid, on databases that send none today: that stays the user's choice.
    """
    for option in ("sale_order_sms_post", "sale_order_sms_confirm"):
        cr.execute(
            SQL(
                "UPDATE res_company SET %(option)s = false WHERE %(option)s AND %(template)s IS NULL",
                option=SQL.identifier(option),
                template=SQL.identifier(f"{option}_template_id"),
            )
        )
