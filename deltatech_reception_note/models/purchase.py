# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from markupsafe import Markup

from odoo import fields, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    reception_type = fields.Selection(
        [("normal", "Normal"), ("rfq_only", "RFQ Only"), ("note", "Reception Note")], string="Type", default="normal"
    )
    delivery_note_no = fields.Char(string="Delivery Note No")
    is_empty = fields.Boolean(string="Is empty", default=False)
    date_sent = fields.Datetime(string="Date sent")
    consumption_ids = fields.One2many(
        "reception.note.consumption",
        "note_id",
        string="Consumed RFQ quantities",
        copy=False,
        help="Quantities taken from the sent RFQs when this reception note was confirmed",
    )
    ignore_quantities = fields.Boolean(
        string="Ignore quantities",
        default=False,
        help="If checked, quantities bigger than those found on rfq's are forced for reception",
    )

    def action_rfq_send(self):
        if self.reception_type != "note":
            return super().action_rfq_send()

    def set_sent(self):
        self.ensure_one()
        self.write({"state": "sent", "date_sent": fields.Datetime.now()})

    def button_confirm(self):
        orders = self
        for order in self:
            if order.reception_type == "rfq_only":
                orders -= order
        if not orders:
            raise UserError(self.env._("Unable to confirm"))

        # Confirmarea standard sare peste comenzile care nu sunt in draft/sent; doar notele care se
        # confirma acum consuma din RFQ-uri, altfel o reconfirmare ar scadea a doua oara.
        notes_to_reduce = orders.filtered(lambda o: o.reception_type == "note" and o.state in ("draft", "sent"))

        res = super(PurchaseOrder, orders).button_confirm()

        for order in notes_to_reduce:
            if order.ignore_quantities:
                lines = order.with_company(order.company_id).reduce_from_rfq()
                if lines:
                    message = Markup(self.env._("Quantities forced on this reception note:<br />"))
                    for line in lines:
                        # Markup.format escapes the values, the <br /> of the translated text stays HTML
                        message += Markup(
                            self.env._("Product [{product_code}]{product_name}: quantity: {quantity} {uom}<br />")
                        ).format(
                            product_code=line["product_id"].default_code,
                            product_name=line["product_id"].name,
                            quantity=line["product_qty"],
                            uom=line["uom"].name,
                        )
                    order.message_post(body=message)
            else:
                order.with_company(order.company_id).reduce_from_rfq()
        return res

    def button_cancel(self):
        # give back to the RFQs what the cancelled reception notes consumed, unless the goods
        # were already received: they would be expected (and received) a second time
        for note in self.filtered("consumption_ids"):
            if "done" in note.picking_ids.mapped("state"):
                raise UserError(
                    self.env._(
                        "The receipt of the reception note %s is already validated, so the note cannot be cancelled.",
                        note.name,
                    )
                )
        self.mapped("consumption_ids").give_back()
        return super().button_cancel()

    def reduce_from_rfq(self):
        self.ensure_one()
        # only the sent RFQs of the reception note company may be consumed
        domain = [
            ("partner_id", "=", self.partner_id.id),
            ("reception_type", "=", "rfq_only"),
            ("state", "=", "sent"),
            ("is_empty", "=", False),
            ("company_id", "=", self.company_id.id),
        ]
        rfq_orders = self.env["purchase.order"].search(domain, order="id")
        found_errors = []
        quantity_errors = []
        lines_to_add = []
        for line in self.order_line:
            # Nota si RFQ-urile pot fi in unitati diferite (nota in bucati, RFQ in baxuri): consumul
            # se calculeaza in unitatea produsului si se scrie inapoi in unitatea fiecarei linii RFQ.
            product_uom = line.product_id.uom_id
            line_qty = line.product_uom_id._compute_quantity(line.product_qty, product_uom, round=False)
            quantity = line_qty
            domain = [
                ("order_id", "in", rfq_orders.ids),
                ("product_id", "=", line.product_id.id),
                ("product_qty", ">", 0.0),
            ]
            rfq_lines = self.env["purchase.order.line"].search(domain)
            rfq_lines = rfq_lines.sorted(key=lambda unsorted_rfq_line: unsorted_rfq_line.date_order)
            if not rfq_lines:
                if not self.ignore_quantities:
                    found_errors.append(
                        self.env._(
                            "The product [%(default_code)s]%(name)s is not found in a sent RFQ. "
                            "Tick 'Ignore quantities' to receive it anyway."
                        )
                        % {"default_code": line.product_id.default_code, "name": line.product_id.name}
                    )

            if not found_errors:
                # check for quantities without writing the rfq lines
                for rfq_line in rfq_lines:
                    rfq_qty = rfq_line.product_uom_id._compute_quantity(rfq_line.product_qty, product_uom, round=False)
                    if product_uom.compare(quantity, rfq_qty) < 0:
                        quantity = 0
                    else:
                        quantity -= rfq_qty
                if not product_uom.is_zero(quantity):
                    # the missing quantity is reported in the unit of the reception note line
                    missing_qty = product_uom._compute_quantity(
                        quantity, line.product_uom_id, rounding_method="HALF-UP"
                    )
                    if not self.ignore_quantities:
                        quantity_errors.append(
                            self.env._(
                                "The quantity %(quantity)s of the [%(default_code)s] %(name)s product is not found "
                                "in a sent RFQ. Tick 'Ignore quantities' to receive it anyway."
                            )
                            % {
                                "quantity": missing_qty,
                                "default_code": line.product_id.default_code,
                                "name": line.product_id.name,
                            }
                        )

                    else:
                        vals = {
                            "product_id": line.product_id,
                            "product_qty": missing_qty,
                            "uom": line.product_uom_id,
                        }
                        lines_to_add.append(vals)
                if not quantity_errors:
                    quantity = line_qty
                    for rfq_line in rfq_lines:
                        rfq_qty = rfq_line.product_uom_id._compute_quantity(
                            rfq_line.product_qty, product_uom, round=False
                        )
                        if product_uom.compare(quantity, rfq_qty) < 0:
                            product_qty = product_uom._compute_quantity(
                                rfq_qty - quantity, rfq_line.product_uom_id, round=False
                            )
                            self._consume_rfq_line(rfq_line, product_qty)
                            quantity = 0
                        else:
                            quantity -= rfq_qty
                            self._consume_rfq_line(rfq_line, 0)
                rfq_lines.order_id.check_if_empty()
        errors = found_errors + quantity_errors
        if errors:
            raise UserError("\n".join(errors))
        return lines_to_add

    def _consume_rfq_line(self, rfq_line, new_qty):
        """Write the remaining quantity on the RFQ line and record what was taken from it."""
        self.ensure_one()
        taken = rfq_line.product_qty - new_qty
        rfq_line.write({"product_qty": new_qty})
        if taken:
            self.env["reception.note.consumption"].create(
                {"note_id": self.id, "rfq_line_id": rfq_line.id, "product_qty": taken}
            )

    def check_if_empty(self):
        for order in self:
            qty = 0.0
            for line in order.order_line:
                qty += line.product_qty
            if qty == 0.0:
                order.write({"is_empty": True})


class ReceptionNoteConsumption(models.Model):
    _name = "reception.note.consumption"
    _description = "Quantity taken from an RFQ line by a reception note"

    note_id = fields.Many2one("purchase.order", required=True, ondelete="cascade", index=True)
    rfq_line_id = fields.Many2one("purchase.order.line", required=True, ondelete="cascade")
    # in the unit of the RFQ line
    product_qty = fields.Float(digits="Product Unit", required=True)

    def give_back(self):
        """Return the quantities to their RFQ lines and forget the consumption."""
        for consumption in self:
            line = consumption.rfq_line_id
            line.write({"product_qty": line.product_qty + consumption.product_qty})
            if line.order_id.is_empty:
                line.order_id.is_empty = False
        self.unlink()
