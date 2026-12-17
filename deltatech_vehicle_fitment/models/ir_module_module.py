# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

import logging
import os

from odoo import api, models
from odoo.modules.module import get_module_path
from odoo.tools.translate import TranslationImporter

_logger = logging.getLogger(__name__)

RO_TERM_PARAM = "deltatech_vehicle_fitment.ro_term"
RO_TERM_VARIANT = os.path.join("i18n_extra", "ro_vehicul.po")


class IrModuleModule(models.Model):
    _inherit = "ir.module.module"

    def _load_module_terms(self, modules, langs, overwrite=False):
        res = super()._load_module_terms(modules, langs, overwrite=overwrite)
        # The usual ro.po of the vehicle modules say "utilaj"; a car parts shop picks "vehicul" in the
        # settings. Odoo keeps the existing translations on update, so the variant is applied again
        # each time the terms of a module are loaded, after the usual files.
        if "ro_RO" in (langs or []) and self._vehicle_ro_term() == "vehicul":
            self._apply_vehicle_ro_term("vehicul", modules)
        return res

    @api.model
    def _vehicle_ro_term(self):
        return self.env["ir.config_parameter"].sudo().get_param(RO_TERM_PARAM, "utilaj")

    @api.model
    def _vehicle_ro_term_modules(self, modules=None):
        """Installed modules that ship the "vehicul" variant of their Romanian translation."""
        if modules is None:
            modules = self.sudo().search([("state", "in", ("installed", "to upgrade"))]).mapped("name")
        result = {}
        for name in modules:
            path = get_module_path(name, display_warning=False)
            if path and os.path.isfile(os.path.join(path, RO_TERM_VARIANT)):
                result[name] = path
        return result

    @api.model
    def _apply_vehicle_ro_term(self, term, modules=None):
        """Overwrite the Romanian terms of the vehicle modules with the chosen variant."""
        if not self.env["res.lang"]._lang_get("ro_RO"):
            return
        importer = TranslationImporter(self.env.cr, verbose=False)
        for name, path in self._vehicle_ro_term_modules(modules).items():
            po_file = RO_TERM_VARIANT if term == "vehicul" else os.path.join("i18n", "ro.po")
            po_path = os.path.join(path, po_file)
            if os.path.isfile(po_path):
                _logger.info("module %s: Romanian term %r from %s", name, term, po_path)
                importer.load_file(po_path, "ro_RO")
        importer.save(force_overwrite=True)
