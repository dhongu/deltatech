# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

MODULE = "deltatech_website_sale_attribute_filter"

# 18.0 views replaced in 19.0 by the filter_*_attributes templates
OBSOLETE_VIEWS = (
    "products_attributes",
    "o_wsale_offcanvas",
    "o_wsale_offcanvas_color_attribute",
)


def migrate(cr, version):
    """Remove the 18.0 views before the 19.0 templates are loaded.

    On the 18.0 -> 19.0 upgrade, `website_sale.o_wsale_offcanvas_color_attribute`
    becomes `website_sale.filter_color_attributes`, and our old extension view
    still inherits it. Its xpath rewrites the `t-foreach`, so the new
    `filter_color_attributes` extension of this module no longer finds
    `//t[@t-foreach='a.value_ids']` and the upgrade stops with a ParseError.
    Obsolete records are only removed at the end of the module update, which
    is too late, so they are removed here.
    """
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    View = env["ir.ui.view"].with_context(active_test=False, _force_unlink=True)
    keys = [f"{MODULE}.{name}" for name in OBSOLETE_VIEWS]
    views = View.browse()
    for xmlid in keys:
        view = env.ref(xmlid, raise_if_not_found=False)
        if view and view._name == "ir.ui.view":
            views |= view
    # website-specific copies (COW) keep the key, not the external id
    views |= View.search([("key", "in", keys)])
    if not views:
        return
    _logger.info("%s: removing %s obsolete 18.0 views: %s", MODULE, len(views), views.ids)
    views.unlink()
    env["ir.model.data"].search(
        [("module", "=", MODULE), ("model", "=", "ir.ui.view"), ("name", "in", OBSOLETE_VIEWS)]
    ).unlink()
