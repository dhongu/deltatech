# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import json

from odoo.modules.migration import load_script
from odoo.tests import TransactionCase, tagged
from odoo.tools import SQL


@tagged("post_install", "-at_install")
class TestSmsSaleMigration(TransactionCase):
    def test_migration_repairs_templates(self):
        template = self.env.ref("deltatech_sms_sale.sms_template_data_sale_order_confirm")
        body = {
            "en_US": "\n    {{ (object.company_id.name + ': We are glad to inform you that your order n° '"
            " + object.name + ' has been confirmed.' ) }}\n  ",
            "ro_RO": "${object.company_id.name}: comanda ${object.name}.",
        }
        self.env.flush_all()
        self.env.cr.execute(
            SQL("UPDATE sms_template SET body = %s::jsonb WHERE id = %s", json.dumps(body), template.id)
        )
        script = load_script(
            "deltatech_sms_sale/migrations/19.0.1.0.7/post-migrate.py", "deltatech_sms_sale_post_19_0_1_0_7"
        )
        script.migrate(self.env.cr, "19.0.1.0.6")
        self.env.cr.execute(SQL("SELECT body FROM sms_template WHERE id = %s", template.id))
        result = self.env.cr.fetchone()[0]
        self.assertEqual(
            result["en_US"],
            "{{ object.company_id.name }}: We are glad to inform you that your order no. {{ object.name }}"
            " has been confirmed.",
        )
        self.assertEqual(result["ro_RO"], "{{ object.company_id.name }}: comanda {{ object.name }}.")
