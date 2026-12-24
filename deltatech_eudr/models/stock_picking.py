# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import UserError

from .eudr_statement import TRACES_PROBLEM_RESULTS


class StockPicking(models.Model):
    _inherit = "stock.picking"

    eudr_statement_ids = fields.Many2many(
        "eudr.statement",
        "eudr_picking_statement_rel",
        "picking_id",
        "statement_id",
        string="EUDR statements received",
        help="Reference and verification numbers printed by the supplier on its delivery note. "
        "On validation they are attached to the received lots.",
    )
    eudr_production_place_ids = fields.Many2many(
        "eudr.production.place",
        "eudr_picking_production_place_rel",
        "picking_id",
        "place_id",
        string="Production places",
        help="When the company is the operator (import, own harvest): on validation a draft "
        "statement is created with these places.",
    )
    eudr_lot_statement_ids = fields.Many2many(
        "eudr.statement", string="EUDR statements of the lots", compute="_compute_eudr"
    )
    eudr_required = fields.Boolean(compute="_compute_eudr")
    eudr_status = fields.Selection(
        [
            ("na", "Not applicable"),
            ("ok", "Complete"),
            ("missing", "EUDR data missing"),
            ("problem", "TRACES problem"),
        ],
        compute="_compute_eudr",
    )

    def _eudr_relevant_lines(self):
        return self.move_line_ids.filtered(lambda line: line.product_id.product_tmpl_id._eudr_is_tracked())

    def _eudr_lines_missing(self):
        """Relevant lines whose lot carries no statement and no production place, once the
        statements and places entered on the picking are taken into account."""
        self.ensure_one()
        lines = self._eudr_relevant_lines()
        pending_receipt = self.picking_type_code == "incoming" and self.state != "done"
        if pending_receipt and (self.eudr_statement_ids or self.eudr_production_place_ids):
            return lines.browse()
        return lines.filtered(
            lambda line: not line.lot_id.eudr_all_statement_ids and not line.lot_id.eudr_all_production_place_ids
        )

    @api.depends(
        "move_line_ids.lot_id",
        "move_line_ids.product_id",
        "eudr_statement_ids",
        "eudr_production_place_ids",
        "state",
        "eudr_statement_ids.verify_result",
    )
    def _compute_eudr(self):
        for picking in self:
            lines = picking._eudr_relevant_lines()
            picking.eudr_required = bool(lines)
            picking.eudr_lot_statement_ids = lines.lot_id.eudr_all_statement_ids
            if not lines:
                picking.eudr_status = "na"
            elif picking._eudr_lines_missing():
                picking.eudr_status = "missing"
            elif (picking.eudr_statement_ids | picking.eudr_lot_statement_ids).filtered(
                lambda statement: statement.verify_result in TRACES_PROBLEM_RESULTS
            ):
                picking.eudr_status = "problem"
            else:
                picking.eudr_status = "ok"

    def _eudr_check_receipt(self):
        for picking in self:
            if picking.picking_type_code != "incoming" or picking.company_id.eudr_missing_policy != "block":
                continue
            missing = picking._eudr_lines_missing()
            if missing:
                details = ", ".join(
                    f"{line.product_id.display_name} ({line.lot_id.name or line.lot_name or '-'})" for line in missing
                )
                raise UserError(
                    self.env._(
                        "EUDR data is missing on %(picking)s for: %(details)s.\n"
                        "Enter the supplier's due diligence reference or the production places "
                        "on the EUDR tab.",
                        picking=picking.name,
                        details=details,
                    )
                )

    def _eudr_operator_activity(self):
        self.ensure_one()
        europe = self.env.ref("base.europe", raise_if_not_found=False)
        country = self.partner_id.commercial_partner_id.country_id
        if country and europe and country not in europe.country_ids:
            return "import"
        return "domestic"

    def _eudr_assign_to_lots(self):
        statement_model = self.env["eudr.statement"]
        for picking in self.filtered(lambda p: p.picking_type_code == "incoming"):
            lines = picking._eudr_relevant_lines().filtered("lot_id")
            if not lines:
                continue
            new_statements = statement_model
            if picking.eudr_production_place_ids:
                # one statement per HS heading and species: the species is part of the statement
                by_heading = defaultdict(lambda: self.env["stock.move.line"])
                for line in lines:
                    product = line.product_id
                    key = (product.eudr_hs_code_id, product.eudr_species_scientific, product.eudr_species_common)
                    by_heading[key] |= line
                for (heading, _scientific, _common), heading_lines in by_heading.items():
                    product = heading_lines[0].product_id
                    net_mass = sum(line._eudr_product_qty() * line.product_id.weight for line in heading_lines)
                    supplementary_qty = 0.0
                    if heading.supplementary_unit == "MTQ":
                        supplementary_qty = sum(line._eudr_volume_m3() for line in heading_lines)
                    new_statements |= statement_model.create(
                        {
                            "source": "own",
                            "state": "draft",
                            "activity": picking._eudr_operator_activity(),
                            "partner_id": picking.partner_id.commercial_partner_id.id,
                            "hs_code_id": heading.id,
                            "species_common": product.eudr_species_common,
                            "species_scientific": product.eudr_species_scientific,
                            "net_mass_kg": net_mass,
                            "supplementary_unit": heading.supplementary_unit,
                            "supplementary_qty": supplementary_qty,
                            "production_place_ids": [fields.Command.set(picking.eudr_production_place_ids.ids)],
                            "internal_reference": picking.name,
                            "picking_id": picking.id,
                            "company_id": picking.company_id.id,
                        }
                    )
            statements = picking.eudr_statement_ids | new_statements
            vals = {}
            if statements:
                vals["eudr_statement_ids"] = [fields.Command.link(s.id) for s in statements]
            if picking.eudr_production_place_ids:
                vals["eudr_production_place_ids"] = [
                    fields.Command.link(p.id) for p in picking.eudr_production_place_ids
                ]
            if vals:
                lines.lot_id.write(vals)
            if new_statements:
                picking.eudr_statement_ids = [fields.Command.link(s.id) for s in new_statements]

    def _action_done(self):
        self._eudr_check_receipt()
        res = super()._action_done()
        self._eudr_assign_to_lots()
        return res

    def action_view_eudr_statements(self):
        self.ensure_one()
        statements = self.eudr_statement_ids | self.eudr_lot_statement_ids
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("EUDR statements"),
            "res_model": "eudr.statement",
            "view_mode": "list,form",
            "domain": [("id", "in", statements.ids)],
        }
