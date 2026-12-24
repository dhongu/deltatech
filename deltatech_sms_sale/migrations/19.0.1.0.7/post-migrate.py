# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import json
import re

from odoo.tools import SQL
from odoo.tools.sql import column_exists

TEMPLATES = {
    "sms_template_data_sale_order_confirm": "confirmed",
    "sms_template_data_sale_order_post": "posted",
}
OLD_BODY = (
    "{{ (object.company_id.name + ': We are glad to inform you that your order n° ' + object.name"
    " + ' has been %s.' ) }}"
)
NEW_BODY = "{{ object.company_id.name }}: We are glad to inform you that your order no. {{ object.name }} has been %s."
# ${object.name}, the placeholder syntax Odoo no longer renders
OLD_PLACEHOLDER = re.compile(r"\$\{\s*(object(?:\.\w+)+)\s*\}")


def _fix_body(body, verb):
    body = OLD_PLACEHOLDER.sub(r"{{ \1 }}", body).strip()
    if body == OLD_BODY % verb:
        return NEW_BODY % verb
    return body


def migrate(cr, version):
    """Repair the shipped templates: they are ``noupdate``, an upgrade does not rewrite them.

    Every language is handled on its own, custom texts keep their wording.
    """
    if not column_exists(cr, "sms_template", "body"):
        return
    for xml_id, verb in TEMPLATES.items():
        cr.execute(
            SQL(
                """
                SELECT t.id, t.body, t.name
                  FROM sms_template t
                  JOIN ir_model_data d ON d.res_id = t.id AND d.model = 'sms.template'
                 WHERE d.module = 'deltatech_sms_sale' AND d.name = %s
                """,
                xml_id,
            )
        )
        for template_id, body, name in cr.fetchall():
            new_body = {lang: _fix_body(value, verb) for lang, value in (body or {}).items() if value}
            new_name = {
                lang: value.replace("Comfirmare", "Confirmare").strip() for lang, value in name.items() if value
            }
            cr.execute(
                SQL(
                    "UPDATE sms_template SET body = %s::jsonb, name = %s::jsonb WHERE id = %s",
                    json.dumps(new_body) if new_body else None,
                    json.dumps(new_name),
                    template_id,
                )
            )
