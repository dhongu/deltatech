# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.tests import TransactionCase, new_test_user


class ScheduledReportCase(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context={**cls.env.context, "tracking_disable": True, "no_reset_password": True})
        group = "deltatech_scheduled_report.group_scheduled_report_user"
        cls.author = new_test_user(
            cls.env, "sr_author", groups=f"base.group_user,{group},base.group_allow_export", tz="Europe/Bucharest"
        )
        cls.other_author = new_test_user(cls.env, "sr_other", groups=f"base.group_user,{group}")
        cls.manager = new_test_user(
            cls.env, "sr_manager", groups="deltatech_scheduled_report.group_scheduled_report_manager"
        )
        cls.agent = new_test_user(cls.env, "sr_agent", groups="base.group_user", tz="Europe/Bucharest")
        cls.partners = cls.env["res.partner"].create(
            [
                {"name": "=1+1", "ref": "SR", "user_id": cls.author.id, "city": "Iasi", "partner_latitude": 10},
                {"name": "Beta <b>", "ref": "SR", "user_id": cls.author.id, "city": "Cluj", "partner_latitude": 5.5},
                {"name": "Gamma", "ref": "SR", "user_id": cls.agent.id, "city": "Iasi", "partner_latitude": 2},
            ]
        )
        cls.report = cls._create_report(cls.author)

    @classmethod
    def _create_report(cls, user, **vals):
        columns = [("name", False), ("city", False), ("partner_latitude", True)]
        return (
            cls.env["scheduled.report"]
            .with_user(user)
            .create(
                {
                    "name": "Test report",
                    "model": "res.partner",
                    "domain": "[('ref', '=', 'SR')]",
                    "sort_field": "name",
                    "tz": "Europe/Bucharest",
                    "column_ids": [Command.create({"field_name": name, "total": total}) for name, total in columns],
                    **vals,
                }
            )
        )

    def _table(self, report=None, user=None):
        report = report or self.report
        return report.sudo()._with_rights_of(user or self.author)._get_table()

    def _names(self, table):
        return [row["cells"][0]["text"] for group in table["groups"] for row in group["rows"]]

    def _restrict_partners(self, user):
        """The user reads only their own partners among the ones of the test."""
        group = self.env["res.groups"].create({"name": "Own partners", "user_ids": [Command.link(user.id)]})
        self.env["ir.rule"].create(
            {
                "name": "Own partners",
                "model_id": self.env["ir.model"]._get_id("res.partner"),
                "domain_force": "['|', ('ref', '!=', 'SR'), ('user_id', '=', user.id)]",
                "groups": [Command.link(group.id)],
            }
        )
