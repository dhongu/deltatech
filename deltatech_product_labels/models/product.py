# ©  2015-2020 Terrabit
# See README.rst file on addons root folder for license details

import textwrap

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval


class ProductTemplate(models.Model):
    _inherit = "product.template"

    label_net_content = fields.Float(
        string="Net Content",
        digits="Product Unit",
        help="Net quantity of the sales unit (for example 500 for a 500 g pack). Used to print the price per "
        "unit of measure on the shelf label.",
    )
    label_net_content_uom_id = fields.Many2one(
        "uom.uom",
        string="Net Content Unit",
        help="Unit in which the net content is expressed (g, ml, cl...).",
    )
    label_unit_price_uom_id = fields.Many2one(
        "uom.uom",
        string="Unit Price Reference",
        help="Unit of measure of the price printed per unit (kg, l, m...). Leave empty to not print it.",
    )

    @api.constrains("label_net_content", "label_net_content_uom_id", "label_unit_price_uom_id")
    def _check_label_unit_price(self):
        for tmpl in self:
            if not tmpl.label_unit_price_uom_id:
                continue
            if tmpl.label_net_content <= 0 or not tmpl.label_net_content_uom_id:
                raise ValidationError(
                    self.env._("%s: set a positive net content and its unit for the price per unit.", tmpl.name)
                )
            if not tmpl.label_net_content_uom_id._has_common_reference(tmpl.label_unit_price_uom_id):
                raise ValidationError(
                    self.env._(
                        "%(name)s: the net content unit and the unit price reference must be of the same kind.",
                        name=tmpl.name,
                    )
                )

    def action_open_label_layout(self):
        get_param = self.env["ir.config_parameter"].sudo().get_param
        override_print_button = safe_eval(get_param("terrabit_labels.override_print_button", "True"))
        action_standard = super().action_open_label_layout()
        if override_print_button:
            xml_id = "deltatech_product_labels.action_action_product_template_label"
            action = self.env["ir.actions.act_window"]._for_xml_id(xml_id)
            return action or action_standard
        else:
            return action_standard


class ProductProduct(models.Model):
    _inherit = "product.product"

    def get_wrapped(self, length):
        return textwrap.wrap(self.with_context(display_default_code=False).display_name, length)

    def action_open_label_layout(self):
        get_param = self.env["ir.config_parameter"].sudo().get_param
        override_print_button = safe_eval(get_param("terrabit_labels.override_print_button", "True"))
        action_standard = super().action_open_label_layout()
        if override_print_button:
            xml_id = "deltatech_product_labels.action_action_product_template_label"
            action = self.env["ir.actions.act_window"]._for_xml_id(xml_id)
            return action or action_standard
        else:
            return action_standard
