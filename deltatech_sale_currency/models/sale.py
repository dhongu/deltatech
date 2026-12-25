# © 2025 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _prepare_invoice(self):
        res = super()._prepare_invoice()

        currency = self.journal_id.currency_id or self.company_id.currency_id
        res["currency_id"] = currency.id

        return res


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)

        if res.get("display_type") == "product" and self.is_downpayment and res.get("quantity", 0) < 0:
            # final invoice: the down payment is reversed with the amount of the down payment invoices,
            # it is not converted again (HG 1/2016, Title VII, point 35 para. (2))
            res["price_unit"] = self._get_downpayment_invoiced_amount(
                self.order_id.journal_id.currency_id or self.order_id.company_id.currency_id
            ) / abs(res["quantity"])
        elif res.get("display_type") == "product":
            company = self.order_id.company_id
            to_currency = self.order_id.journal_id.currency_id or company.currency_id
            from_currency = self.order_id.pricelist_id.currency_id
            if from_currency and to_currency and from_currency != to_currency:
                date_eval = fields.Date.context_today(self)
                price_unit = from_currency._convert(res["price_unit"], to_currency, company, date_eval)
                res["price_unit"] = price_unit

        return res

    def _get_downpayment_invoiced_amount(self, currency):
        """Posted down payment invoices of this line, in the currency of the final invoice.

        While none is posted, the draft ones count: the down payment is not left out of the final invoice.
        """
        self.ensure_one()
        amount = 0.0
        lines = self.invoice_lines.filtered(lambda l: l.move_id.move_type in ("out_invoice", "out_refund"))
        lines = lines.filtered(lambda l: l.move_id.state == "posted") or lines.filtered(
            lambda l: l.move_id.state == "draft"
        )
        for line in lines:
            if line.currency_id != currency:
                raise UserError(
                    self.env._(
                        "The down payment invoice %(invoice)s is in %(currency)s, but the final invoice is in "
                        "%(final)s. Issue both in the same currency.",
                        invoice=line.move_id.name,
                        currency=line.currency_id.name,
                        final=currency.name,
                    )
                )
            sign = 1 if line.move_id.move_type == "out_invoice" else -1
            amount += sign * line.price_unit * line.quantity
        return amount

    def _get_downpayment_line_price_unit(self, invoices):
        self.ensure_one()
        amount = 0.0
        for line in self.invoice_lines.filtered(lambda l: l.move_id.state == "posted" and l.move_id not in invoices):
            price_unit = line.price_unit
            if line.currency_id and line.currency_id != self.currency_id:
                move = line.move_id
                if move.sale_customer_rate > 0 and move.sale_source_currency_id == self.currency_id:
                    # the rate of the down payment invoice, also when typed by hand
                    price_unit = price_unit / move.sale_customer_rate
                else:
                    price_unit = line.currency_id._convert(
                        price_unit,
                        self.currency_id,
                        line.company_id,
                        move.invoice_date or move.date or fields.Date.context_today(line),
                    )
            amount += price_unit if line.move_id.move_type == "out_invoice" else -price_unit
        return amount
