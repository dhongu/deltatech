# ©  2008-2019 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import models
from odoo.exceptions import UserError


class AccountInvoice(models.Model):
    _inherit = "account.move"

    def action_post(self):
        # inainte de a face notele contabile trebuie sa verifica daca toate pozitiile din factura de achizitie
        # sunt legate de o comanda de aprovizonaoare

        purchase_invoices = self.filtered(lambda inv: inv.move_type == "in_invoice")
        if purchase_invoices:
            purchase_invoices.add_to_purchase()
            purchase_orders = self.get_purchase_from_invoice()
            # verific daca comanda de achizitie este confirmata
            if purchase_orders.filtered(lambda order: order.state not in ["purchase", "done"]):
                return {
                    "type": "ir.actions.client",
                    "tag": "display_notification",
                    "params": {
                        "title": "Confirm purchase order",
                        "message": self.env._("Please confirm purchase order before posting invoice"),
                        "sticky": True,
                        "next": {"type": "ir.actions.act_window_close"},
                    },
                }

            purchase_orders.receipt_to_stock()
        return super().action_post()

    def add_to_purchase(self):
        """
        Verifica daca toate pozitiile din factura de achizitie se regasesc intr-o comanda de achizitie.
        sunt 2 variante: sa caut o comanda de aprovizonare
                            sau sa fac o comanda noua.
        """

        for invoice in self:
            if invoice.state != "draft":
                continue
            if invoice.move_type not in ["in_invoice", "in_refund"]:
                continue

            if not invoice.invoice_date:
                raise UserError(self.env._("Please enter invoice date"))
            # exista o comanda de achizitie legata de aceasta factura ?
            purchase_order = self.env["purchase.order"]
            for line in invoice.invoice_line_ids:
                purchase_order |= line.purchase_line_id.order_id

            # am gasit linii care nu sunt in comanda de achizitie
            lines_without_purchase = invoice.invoice_line_ids.filtered(lambda line: not line.purchase_line_id)
            # doar pentru prousele stocabile
            lines_without_purchase = lines_without_purchase.filtered(
                lambda line: line.product_id.type == "consu" and line.product_id.is_storable is True
            )
            if lines_without_purchase:
                # An unmatched bill line is not necessarily a new purchase.
                # Check all linked orders before adding any lines or creating a new RFQ.
                # An order line fully billed through this bill cannot be matched again, so a further
                # bill line with the same product (e.g. free goods) is a real addition.
                matched_lines = invoice.invoice_line_ids.purchase_line_id
                open_lines = purchase_order.order_line.filtered(
                    lambda line: line.product_id
                    and (line not in matched_lines or line.uom_id.compare(line.qty_invoiced, line.product_qty) < 0)
                )
                conflicts = lines_without_purchase.product_id & open_lines.product_id
                if conflicts:
                    raise UserError(
                        self.env._(
                            "Products already on a linked purchase order: %(products)s. "
                            "Match the bill lines to the existing order lines before posting. "
                            "For additional quantities, update the purchase order first.",
                            products=", ".join(conflicts.mapped("display_name")),
                        )
                    )

                if len(purchase_order) != 1:
                    purchase_order = (
                        self.env["purchase.order"]
                        .with_company(invoice.company_id)
                        .create(
                            {
                                "company_id": invoice.company_id.id,
                                "partner_id": invoice.partner_id.id,
                                "date_order": invoice.invoice_date,
                                "partner_ref": invoice.ref,
                                "fiscal_position_id": invoice.fiscal_position_id.id,
                                "from_invoice_id": invoice.id,
                                "currency_id": invoice.currency_id.id,  # Preluare Moneda in comanda de achizitie
                                # The copied unit prices keep their meaning only in the bill's tax mode.
                                "document_tax_mode": invoice.document_tax_mode,
                                # "group_id": procurement_group.id
                            }
                        )
                    )
                elif purchase_order.document_tax_mode != invoice.document_tax_mode:
                    modes = dict(invoice._fields["document_tax_mode"]._description_selection(self.env))
                    raise UserError(
                        self.env._(
                            "The bill uses %(bill_mode)s prices, but purchase order %(order)s uses "
                            "%(order_mode)s prices. Use the same tax mode on both before posting.",
                            bill_mode=modes.get(invoice.document_tax_mode),
                            order=purchase_order.name,
                            order_mode=modes.get(purchase_order.document_tax_mode),
                        )
                    )

                for line in lines_without_purchase:
                    price_unit = line.price_unit
                    if invoice.currency_id != purchase_order.currency_id:
                        # A reused order keeps its own currency: convert the bill price at the bill date.
                        price_unit = invoice.currency_id._convert(
                            price_unit,
                            purchase_order.currency_id,
                            invoice.company_id,
                            invoice.invoice_date,
                            round=False,
                        )
                    line_po = (
                        self.env["purchase.order.line"]
                        .with_company(invoice.company_id)
                        .create(
                            {
                                "order_id": purchase_order.id,
                                "date_planned": invoice.invoice_date,
                                "sequence": line.sequence,
                                "product_id": line.product_id.id,
                                "uom_id": line.product_uom_id.id,
                                "name": line.name,
                                "price_unit": price_unit,
                                "product_qty": line.quantity,
                                "discount": line.discount,
                                "tax_ids": [(6, 0, line.tax_ids.ids)],
                                # the analytic allocation of the bill line must also be on the generated order line (#4206)
                                "analytic_distribution": line.analytic_distribution,
                            }
                        )
                    )
                    line.write(
                        {
                            "purchase_line_id": line_po.id,
                            # 'purchase_id': purchase_order.id,
                        }
                    )
                if purchase_order.from_invoice_id:
                    # am eliminat contextul pentru ca se timitea move_type in  procurement.group
                    # purchase_order.with_context({}).button_confirm()  # confirma comanda de achizitie
                    purchase_order.message_post_with_source(
                        "mail.message_origin_link",
                        render_values={"self": purchase_order, "origin": invoice},
                        subtype_id=self.env.ref("mail.mt_note").id,
                    )
                    link = (
                        "<a href=# data-oe-model=purchase.order data-oe-id="
                        + str(purchase_order.id)
                        + ">"
                        + purchase_order.name
                        + "</a>"
                    )
                    message = self.env._("The purchase order %s was generated.", link)
                    invoice.message_post(body=message)

    def get_purchase_from_invoice(self):
        purchase_orders = self.env["purchase.order"]
        for invoice in self:
            for line in invoice.invoice_line_ids:
                purchase_orders |= line.purchase_line_id.order_id

        return purchase_orders.filtered(lambda order: order.from_invoice_id)
