# ©  2025 Terrabit
#              Voicu Stefan <stefan(@)terrabit(.)ro
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.exceptions import AccessError

# Codurile sunt fixe (mapate în product.template._get_visibility_checks);
# ponderile și starea activ/inactiv sunt configurabile fără cod.
CRITERION_CODES = [
    ("seo", "Complete SEO (title + description + keywords)"),
    ("main_image", "Main image"),
    ("website_description", "Website description (long)"),
    ("public_category", "Public category"),
    ("gallery", "Image gallery (≥ 2)"),
    ("ecommerce_description", "eCommerce description (short)"),
    ("sale_price", "Sales price set"),
    ("default_code", "Internal reference (SKU)"),
]


class ProductVisibilityCriterion(models.Model):
    _name = "deltatech.product.visibility.criterion"
    _description = "Product Visibility Criterion"
    _order = "sequence, weight desc, id"

    name = fields.Char(required=True, translate=True)
    code = fields.Selection(selection=CRITERION_CODES, required=True)
    weight = fields.Integer(default=10, required=True, help="Points granted when the criterion is met.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _code_uniq = models.Constraint(
        "unique(code)",
        "There is already a criterion for this type of check.",
    )
    _weight_positive = models.Constraint(
        "CHECK(weight >= 0)",
        "The weight of a criterion cannot be negative.",
    )

    def action_recompute_scores(self):
        """Reevaluează scorul pentru toate produsele (util după modificarea ponderilor).

        Recalcularea scrie doar câmpurile calculate ale scorului, deci rulează cu ``sudo``;
        o pot porni doar administratorii, la fel ca modificarea ponderilor.
        """
        if not self.env.user.has_group("base.group_system"):
            raise AccessError(self.env._("Only administrators can recompute the visibility scores."))
        # și produsele arhivate, dar calculul se face în contextul obișnuit
        products = self.env["product.template"].sudo().with_context(active_test=False).search([])
        products.with_context(active_test=True)._compute_website_visibility()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": self.env._("The visibility scores have been recomputed."),
                "next": {"type": "ir.actions.act_window_close"},
            },
        }
