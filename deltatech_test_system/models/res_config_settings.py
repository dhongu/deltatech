# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

import logging

import odoo
from odoo import fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    database_is_neutralized = fields.Boolean(config_parameter="database.is_neutralized")
    confirm_neutralization = fields.Boolean(
        string="Confirm Neutralization",
        help="Required to neutralize the database: the neutralization scripts of the installed modules are run "
        "and unchecking the setting afterwards does not undo them.",
    )

    def get_installed_modules(self):
        self.env.cr.execute(
            """
            SELECT name
              FROM ir_module_module
             WHERE state IN ('installed', 'to upgrade', 'to remove');
        """
        )
        return [result[0] for result in self.env.cr.fetchall()]

    def get_neutralization_queries(self, modules):
        # neutralization for each module
        for module in modules:
            try:
                filename = odoo.tools.file_path(f"{module}/data/neutralize.sql")
            except FileNotFoundError:
                continue
            if filename:
                with odoo.tools.misc.file_open(filename) as file:
                    yield file.read().strip()

    def neutralize_database(self):
        installed_modules = self.get_installed_modules()
        queries = self.get_neutralization_queries(installed_modules)
        for query in queries:
            self.env.cr.execute(query)
        _logger.info("Neutralization finished")

    def set_values(self):
        # Odoo 20: typed config parameters; the core reads this one with `get_bool`
        is_neutralized = self.env["ir.config_parameter"].sudo().get_bool("database.is_neutralized")
        if not is_neutralized and self.database_is_neutralized and not self.confirm_neutralization:
            raise UserError(
                self.env._(
                    "Neutralizing the database runs the neutralization scripts of the installed modules "
                    "and cannot be undone by unchecking the setting. "
                    "Check «Confirm Neutralization» to proceed."
                )
            )
        res = super().set_values()

        if not is_neutralized and self.database_is_neutralized:
            self.neutralize_database()

        self.env.ref("web.neutralize_banner").write({"active": self.database_is_neutralized})

        return res
