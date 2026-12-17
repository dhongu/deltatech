# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval


class ProductList(models.Model):
    _name = "product.list"
    _description = "Product List"

    name = fields.Char(string="Name", required=True)
    products_domain = fields.Char(string="Products", default=[["sale_ok", "=", True]])
    active = fields.Boolean(default=True)
    limit = fields.Integer(string="Limit", default=80, required=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)

    @api.constrains("products_domain")
    def _check_products_domain(self):
        """The domain is read with safe_eval, so it must be a Python list (``True``, not JSON ``true``)."""
        for item in self:
            if not item.products_domain:
                continue
            try:
                domain = safe_eval(item.products_domain)
            except Exception as err:
                raise ValidationError(
                    self.env._("The product domain is not valid (%(domain)s): %(error)s")
                    % {"domain": item.products_domain, "error": err}
                ) from err
            if not isinstance(domain, list | tuple):
                raise ValidationError(self.env._("The product domain must be a list."))
