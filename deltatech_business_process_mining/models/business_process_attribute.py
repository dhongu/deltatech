# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BusinessProcessAttribute(models.Model):
    _name = "business.process.attribute"
    _description = "Business Process Mining Attribute"
    _order = "process_id, sequence, id"

    process_id = fields.Many2one("business.process", required=True, ondelete="cascade", index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True)
    field_path = fields.Char(required=True, help="Field path on the case record, e.g. partner_id.country_id")
    attr_type = fields.Selection(
        [("categorical", "Categorical"), ("numeric", "Numeric")],
        string="Type",
        required=True,
        default="categorical",
    )

    @api.constrains("field_path", "process_id")
    def _check_field_path(self):
        for attr in self:
            model_name = attr.process_id.case_model_id.model
            if not model_name or model_name not in self.env:
                continue
            for part in attr.field_path.split("."):
                field = self.env[model_name]._fields.get(part.strip())
                if not field:
                    raise ValidationError(
                        self.env._(
                            "Field path '%(path)s' is not valid on %(model)s.",
                            path=attr.field_path,
                            model=attr.process_id.case_model_id.model,
                        )
                    )
                model_name = field.comodel_name if field.relational else model_name

    def _value_of(self, record):
        """Return ``(value_char, value_float)`` of this attribute on a case record."""
        self.ensure_one()
        try:
            value = record.mapped(self.field_path)
        except (KeyError, AttributeError):
            return False, 0.0
        if self.attr_type == "numeric":
            numbers = [v for v in value if isinstance(v, int | float) and not isinstance(v, bool)]
            return False, float(numbers[0]) if numbers else 0.0
        if isinstance(value, models.BaseModel):
            return (value[:1].display_name or False), 0.0
        values = [v for v in value if v not in (False, None, "")]
        return (str(values[0]) if values else False), 0.0
