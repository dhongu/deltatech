# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class VariantReferenceWizard(models.TransientModel):
    _name = "variant.reference.wizard"
    _description = "Recalculate Variant References"

    line_ids = fields.One2many("variant.reference.wizard.line", "wizard_id")

    @api.model
    def _create_from_variants(self, variants):
        preview = variants._get_variant_reference_preview()
        if not preview:
            raise UserError(self.env._("None of the selected products has a variant reference root."))
        return self.create(
            {
                "line_ids": [
                    Command.create(
                        {
                            "product_id": line["product"].id,
                            "old_code": line["product"].default_code,
                            "new_code": line["new_code"],
                            "state": line["state"],
                            "note": ", ".join(line["missing"]),
                            "apply": line["state"] == "change",
                        }
                    )
                    for line in preview
                ]
            }
        )

    def _get_action(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Recalculate Variant References"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }

    def action_apply(self):
        self.ensure_one()
        selected = self.line_ids.filtered("apply").product_id
        if not selected:
            raise UserError(self.env._("No variant is selected."))
        # computed again: codes or products may have changed since the preview
        preview = selected.product_tmpl_id.product_variant_ids._get_variant_reference_preview()
        changes = []
        for line in preview:
            variant = line["product"]
            if variant not in selected:
                continue
            if line["state"] == "missing_code":
                raise UserError(
                    self.env._(
                        "%(product)s: values without reference code: %(values)s",
                        product=variant.display_name,
                        values=", ".join(line["missing"]),
                    )
                )
            if line["state"] == "duplicate":
                raise UserError(
                    self.env._(
                        "%(product)s: the reference %(code)s would be duplicated. "
                        "Use different codes or add the attribute that tells the variants apart.",
                        product=variant.display_name,
                        code=line["new_code"],
                    )
                )
            changes.append((variant, variant.default_code, line["new_code"]))

        # cleared first, so that two variants can swap their references
        for variant, old, new in changes:
            if old and old != new:
                variant.default_code = False
        for variant, _old, new in changes:
            variant.write({"default_code": new, "variant_reference_generated": new})

        # the old references stay traceable for imports and connectors
        for template in selected.product_tmpl_id:
            history = [
                f"{old} → {new}"
                for variant, old, new in changes
                if variant.product_tmpl_id == template and old and old != new
            ]
            if history:
                template.message_post(body=self.env._("Variant references recalculated: %s", "; ".join(history)))
        return {"type": "ir.actions.act_window_close"}


class VariantReferenceWizardLine(models.TransientModel):
    _name = "variant.reference.wizard.line"
    _description = "Recalculate Variant References Line"

    wizard_id = fields.Many2one("variant.reference.wizard", required=True, ondelete="cascade")
    apply = fields.Boolean()
    product_id = fields.Many2one("product.product", string="Variant", required=True, ondelete="cascade")
    old_code = fields.Char(string="Current Reference")
    new_code = fields.Char(string="New Reference")
    state = fields.Selection(
        [
            ("change", "Will change"),
            ("manual", "Set by hand or by another source"),
            ("unchanged", "Unchanged"),
            ("missing_code", "Value without code"),
            ("duplicate", "Duplicate reference"),
        ],
        string="Status",
    )
    note = fields.Char(string="Values without Code")
