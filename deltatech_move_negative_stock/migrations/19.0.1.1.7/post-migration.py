# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Reload the negative stock e-mail template on existing databases.

``data/mail_data.xml`` is ``noupdate="1"``, so ``-u`` never rewrites the
template: the reformatted body (product code from ``display_name``, quantity
rounded to the 'Product Unit' precision) would only reach new installs. The
translations of a noupdate record are not overwritten on upgrade either, which
is why the Romanian subject added in 19.0.1.1.6 never showed up.

A template the customer edited is left alone: the reload runs only while the
body still prints ``product.default_code`` the way every previous version did.
"""

import logging

from odoo import SUPERUSER_ID, api
from odoo.tools.convert import convert_file
from odoo.tools.translate import TranslationImporter, get_po_paths

_logger = logging.getLogger(__name__)

MODULE = "deltatech_move_negative_stock"
XMLID = f"{MODULE}.mail_template_negative_stock"


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    template = env.ref(XMLID, raise_if_not_found=False)
    if not template:
        return
    if "product.default_code" not in (template.with_context(lang="en_US").body_html or ""):
        _logger.info("Template %s was customised, it is not reloaded", XMLID)
        return

    # mode="init" bypasses the noupdate skip of the XML loader; the file holds
    # only this template.
    convert_file(env, MODULE, "data/mail_data.xml", {}, mode="init", noupdate=True)

    importer = TranslationImporter(cr, verbose=False)
    for lang in env["res.lang"].search([("code", "!=", "en_US")]).mapped("code"):
        for po_path in get_po_paths(MODULE, lang):
            importer.load_file(po_path, lang, xmlids={XMLID})
    importer.save(force_overwrite=True)
    _logger.info("Template %s reloaded with its translations", XMLID)
