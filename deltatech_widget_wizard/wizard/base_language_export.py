# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import ast

from odoo import models
from odoo.exceptions import UserError


class BaseLanguageExport(models.TransientModel):
    _inherit = "base.language.export"

    def _step_validate_export_scope(self):
        """Step "What to export" of the demo: the domain must be a valid domain of the model."""
        self.ensure_one()
        if self.export_type != "model" or not self.model_id:
            return
        try:
            domain = ast.literal_eval(self.domain or "[]")
            self.env[self.model_id.model].search_count(domain, limit=1)
        except Exception as e:
            raise UserError(self.env._("The domain is not valid for %(model)s.", model=self.model_id.name)) from e
