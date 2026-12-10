# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    eudr_relevant = fields.Boolean(
        string="EUDR relevant",
        help="Product listed in Annex I of Regulation (EU) 2023/1115: origin and due diligence "
        "references are tracked by lot.",
    )
    eudr_hs_code_id = fields.Many2one("eudr.hs.code", string="EUDR HS heading")
    eudr_species_common = fields.Char(string="Species (common name)")
    eudr_species_scientific = fields.Char(string="Species (scientific name)")
    eudr_used_exempt = fields.Boolean(
        string="Outside EUDR scope",
        help="Used/second-hand goods, waste or packaging used only to support another product: "
        "excluded from Annex I, no EUDR checks.",
    )

    def _eudr_is_tracked(self):
        """True when the product is subject to EUDR checks."""
        self.ensure_one()
        return self.eudr_relevant and not self.eudr_used_exempt

    @api.constrains("eudr_relevant", "eudr_hs_code_id", "tracking", "is_storable")
    def _check_eudr(self):
        for product in self.filtered("eudr_relevant"):
            if not product.eudr_hs_code_id:
                raise ValidationError(
                    self.env._("Product %s is EUDR relevant: choose its Annex I heading.", product.display_name)
                )
            if not product.eudr_used_exempt and product.tracking not in ("lot", "serial"):
                raise ValidationError(
                    self.env._(
                        "Product %s is EUDR relevant: it must be tracked by lots or serial numbers, "
                        "so that due diligence references follow the goods.",
                        product.display_name,
                    )
                )
