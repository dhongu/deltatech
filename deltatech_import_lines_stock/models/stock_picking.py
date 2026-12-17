# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import api, models
from odoo.exceptions import UserError

from .lot_lookup import duplicate_serials, find_lots


class StockPicking(models.Model):
    _name = "stock.picking"
    _inherit = ["stock.picking", "import.lines.mixin"]

    def _import_lines_check(self):
        self.ensure_one()
        if self.state in ("done", "cancel"):
            raise UserError(self.env._("Lines cannot be imported in a done or cancelled transfer."))
        return True

    @api.model
    def _import_lines_targets(self):
        return super()._import_lines_targets() + ["lot"]

    def _import_lines_partner(self):
        return self.partner_id

    def _import_lines_company(self):
        return self.company_id

    def _import_lines_product_domain(self):
        return super()._import_lines_product_domain() + [("type", "=", "consu")]

    def _import_lines_can_create_lots(self):
        return self.picking_type_code == "incoming" and self.picking_type_id.use_create_lots

    def _import_lines_check_rows(self, rows):
        errors = super()._import_lines_check_rows(rows)
        lots = find_lots(self.env, self._import_lines_company(), rows)
        duplicates = duplicate_serials(rows)
        return [
            error or self._import_lines_check_lot(row, lots, duplicates)
            for row, error in zip(rows, errors, strict=True)
        ]

    def _import_lines_check_lot(self, row, lots, duplicates):
        lot_name = row.get("lot_name")
        if not lot_name:
            return False
        product = row["product"]
        if product.tracking == "none":
            return "lot_error", self.env._("%s is not tracked by lot or serial number.", product.display_name)
        if product.tracking == "serial" and row["quantity"] != 1:
            return "lot_error", self.env._("The quantity of serial number %s must be 1.", lot_name)
        if (product.id, lot_name) in duplicates:
            return "lot_error", self.env._("Serial number %s appears on several rows.", lot_name)
        if (product.id, lot_name) not in lots and not self._import_lines_can_create_lots():
            return "lot_error", self.env._("Lot %s does not exist and this operation cannot create lots.", lot_name)
        return False

    def _import_lines_prepare_move(self, row):
        product = row["product"]
        vals = {
            "product_id": product.id,
            "product_uom_qty": row["quantity"],
            "product_uom": (row["uom"] or product.uom_id).id,
            "location_id": self.location_id.id,
            "location_dest_id": self.location_dest_id.id,
        }
        if row.get("description"):
            vals["description_picking"] = row["description"]
        return vals

    def _import_lines_create(self, rows, wizard):
        self.ensure_one()
        # default_picking_id marks the moves added to a confirmed transfer as additional
        moves = (
            self.env["stock.move"]
            .with_context(default_picking_id=self.id)
            .create([dict(self._import_lines_prepare_move(row), picking_id=self.id) for row in rows])
        )
        # the lots are set before the confirmation, which can merge the new moves into the existing ones
        lots = find_lots(self.env, self._import_lines_company(), rows)
        for row, move in zip(rows, moves, strict=True):
            if row.get("lot_name"):
                self._import_lines_set_lot(move, row, lots.get((move.product_id.id, row["lot_name"])))
        self._autoconfirm_picking()

    def _import_lines_set_lot(self, move, row, lot):
        move.move_line_ids.unlink()
        # the helper expects the quantity in the product unit, the row is in its own unit
        quantity = (row["uom"] or move.product_id.uom_id)._compute_quantity(row["quantity"], move.product_id.uom_id)
        vals = move._prepare_move_line_vals(quantity=quantity)
        if lot:
            vals["lot_id"] = lot.id
        else:
            vals["lot_name"] = row["lot_name"]
        self.env["stock.move.line"].create(vals)
