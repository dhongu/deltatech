# © 2025 Deltatech
# See README.rst file on the addons root folder for license details


from odoo import models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_is_zero


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        """
        Check if the pickings have complete sets before validate
        :return: super()
        """
        errors = []
        for picking in self:
            error = picking.check_complete_set()
            if error:
                errors.append(error)
        if errors:
            raise UserError("\n".join(errors))

        return super().button_validate()

    def check_complete_set(self):
        """
        Check if one picking has complete sets
        Only the moves that will be validated are checked: the picked ones when any move is
        picked, else all the moves. Returns are not checked. The moves are grouped by sale
        order line and set, so the same set sold on several order lines is checked per line.
        :return: False if all complete sets are present, else return an error message
        """
        self.ensure_one()
        if self.picking_type_code != "outgoing":
            return False
        moves = self.move_ids.filtered(
            lambda move: move.state not in ("done", "cancel") and not move.origin_returned_move_id
        )
        if any(moves.mapped("picked")):
            moves = moves.filtered("picked")
        moves = moves.filtered(
            lambda move: move.bom_line_id
            and move.sale_line_id
            and move.bom_line_id.bom_id.type == "phantom"
            and move.bom_line_id.bom_id.restrict_incomplete_delivery
        )
        groups = {}
        for move in moves:
            key = (move.sale_line_id, move.bom_line_id.bom_id)
            groups[key] = groups.get(key, self.env["stock.move"]) | move

        for (_sale_line, bom), set_moves in groups.items():
            error = self._check_complete_set_moves(bom, set_moves)
            if error:
                return error
        return False

    def _check_complete_set_moves(self, bom, set_moves):
        """
        Check that the moves of one set (one sale order line) form complete sets
        :return: False if the set is complete, else return an error message
        """
        set_name = bom.product_id.display_name if bom.product_id else bom.product_tmpl_id.display_name
        quantities = []
        for bom_line in bom.bom_line_ids:
            line_moves = set_moves.filtered(lambda move, bom_line=bom_line: move.bom_line_id == bom_line)
            qty = sum(
                move.product_uom._compute_quantity(move.quantity, bom_line.product_uom_id, round=False)
                for move in line_moves
            )
            quantities.append((bom_line, qty))
        rounding = {bom_line: bom_line.product_uom_id.rounding for bom_line, _qty in quantities}
        if all(float_is_zero(qty, precision_rounding=rounding[bom_line]) for bom_line, qty in quantities):
            return False
        for bom_line, qty in quantities:
            if float_is_zero(qty, precision_rounding=rounding[bom_line]):
                return self.env._(
                    "Set delivery restriction: missing product %(product)s in picking %(picking)s for set %(set)s",
                    product=bom_line.product_id.name,
                    picking=self.name,
                    set=set_name,
                )
        # the first component gives the number of sets
        first_line, first_qty = quantities[0]
        set_factor = first_qty / first_line.product_qty if first_line.product_qty else 0
        for bom_line, qty in quantities[1:]:
            if float_compare(bom_line.product_qty * set_factor, qty, precision_rounding=rounding[bom_line]):
                return self.env._(
                    "Set delivery restriction: quantity mismatch for product %(product)s "
                    "in picking %(picking)s for set %(set)s",
                    product=bom_line.product_id.name,
                    picking=self.name,
                    set=set_name,
                )
        return False
