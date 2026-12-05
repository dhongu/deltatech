# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import api, fields, models


class ProductPublicCategory(models.Model):
    _inherit = "product.public.category"

    active = fields.Boolean(
        "Active",
        default=True,
        help="If unchecked, it will allow you to hide the category without removing it.",
    )

    @api.depends("parents_and_self")
    @api.depends_context("show_parent_categories")
    def _compute_display_name(self):
        """Keep archived categories in the path of the display name.

        Core builds the name from ``parents_and_self``, a many2many that drops
        inactive records when read: an archived category lost its own name (and
        its children lost the archived parent). Rebuild the chain from
        ``parent_path`` without the active filter (dhongu/deltatech#4535).
        """
        super()._compute_display_name()
        if not self.env.context.get("show_parent_categories", True):
            return
        Category = self.with_context(active_test=False)
        for category in self:
            if category.parent_path:
                chain = Category.browse([int(p) for p in category.parent_path.split("/")[:-1]])
            else:
                chain = category
            category.display_name = " / ".join(chain.mapped(lambda cat: cat.name or self.env._("New")))
