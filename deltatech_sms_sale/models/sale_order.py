# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    # 20.0: garda `threading.current_thread().testing` (moartă din 19.0) a fost scoasă. În teste
    # niciun SMS nu pleacă real: `iap_jsonrpc` refuză apelul, iar testele folosesc un mock IAP.
    # La instalare (registrul nu e gata) nu se trimite nimic, ca în mail.thread: comenzile confirmate
    # din datele demo ar cere contul IAP printr-un cursor nou, blocat de tranzacția de instalare.

    def _is_covered_by_confirmation_sms(self):
        self.ensure_one()
        company = self.company_id
        return (
            self.state == "sale" and company.sale_order_sms_confirm and bool(company.sale_order_sms_confirm_template_id)
        )

    def _send_order_confirmation_mail(self):
        if not self.env.registry.ready:
            return super()._send_order_confirmation_mail()
        # one SMS per step: a confirmed order gets the confirmation SMS only, when that one is set up
        sales = self.filtered(
            lambda o: (
                o.company_id.sale_order_sms_post and o.partner_id.phone and not o._is_covered_by_confirmation_sms()
            )
        )
        for sale in sales:
            # Sudo as the user has not always the right to read this sms template.
            template = sale.company_id.sudo().sale_order_sms_post_template_id
            sale.with_context(mail_notify_author=True)._message_sms_with_template(
                template=template,
                partner_ids=sale.partner_id.ids,
                put_in_queue=False,
            )
        return super()._send_order_confirmation_mail()

    def action_confirm(self):
        res = super().action_confirm()
        if not self.env.registry.ready:
            return res
        sales = self.filtered(lambda p: p.company_id.sale_order_sms_confirm and p.partner_id.phone)
        for sale in sales:
            # Sudo as the user has not always the right to read this sms template.
            template = sale.company_id.sudo().sale_order_sms_confirm_template_id
            sale.with_context(mail_notify_author=True)._message_sms_with_template(
                template=template,
                partner_ids=sale.partner_id.ids,
                put_in_queue=False,
            )
        return res
