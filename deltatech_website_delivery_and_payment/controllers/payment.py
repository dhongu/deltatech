# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.exceptions import ValidationError

from odoo.addons.website_sale.controllers import payment as website_sale_payment


class PaymentPortal(website_sale_payment.PaymentPortal):
    def _validate_transaction_for_order(self, transaction, sale_order):
        """Enforce on the server the provider restrictions that otherwise only filter the displayed list."""
        provider = transaction.provider_id
        if provider._is_restricted_for_order(sale_order) or provider.is_restricted(sale_order.partner_id):
            raise ValidationError(sale_order.env._("This payment method is not available for your order."))
        return super()._validate_transaction_for_order(transaction, sale_order)
