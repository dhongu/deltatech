# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    sms_post_queued = fields.Boolean(
        "Order SMS Queued",
        copy=False,
        readonly=True,
        help="The order-received SMS has been queued for this order; it is not queued again.",
    )
    sms_confirm_queued = fields.Boolean(
        "Confirmation SMS Queued",
        copy=False,
        readonly=True,
        help="The confirmation SMS has been queued for this order; it is not queued again.",
    )

    def _queue_sale_sms(self, enabled_field, template_field, flag_field):
        """Queue the SMS of the given notification, once per order.

        The SMS is only created here (state ``outgoing``), in the transaction of the
        order. It is sent by the SMS queue cron, which ``sms.sms`` triggers on create
        and which runs only after the commit: a rolled-back confirmation leaves no SMS
        behind, and a retried transaction queues a single one.
        """
        sales = self.filtered(lambda o: o.company_id[enabled_field] and o.partner_id.phone and not o[flag_field])
        for sale in sales:
            # Sudo as the user has not always the right to read this sms template.
            template = sale.company_id.sudo()[template_field]
            if not template:
                continue
            sale.with_context(mail_notify_author=True)._message_sms_with_template(
                template=template,
                partner_ids=sale.partner_id.ids,
                put_in_queue=True,
            )
            sale[flag_field] = True

    def _is_covered_by_confirmation_sms(self):
        self.ensure_one()
        company = self.company_id
        return (
            self.state == "sale" and company.sale_order_sms_confirm and bool(company.sale_order_sms_confirm_template_id)
        )

    def _send_order_confirmation_mail(self):
        # one SMS per step: a confirmed order gets the confirmation SMS only, when that one is set up
        orders = self.filtered(lambda order: not order._is_covered_by_confirmation_sms())
        orders._queue_sale_sms("sale_order_sms_post", "sale_order_sms_post_template_id", "sms_post_queued")
        return super()._send_order_confirmation_mail()

    def action_confirm(self):
        res = super().action_confirm()
        self._queue_sale_sms("sale_order_sms_confirm", "sale_order_sms_confirm_template_id", "sms_confirm_queued")
        return res
