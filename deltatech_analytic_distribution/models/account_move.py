from odoo import models
from odoo.exceptions import ValidationError


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_post(self):
        res = super().action_post()
        # action_post can receive several moves (e.g. posting from the list view), validate each one.
        # The switch is read from the company of each move, not from the current company of the user.
        vendor_bills = self.filtered(
            lambda move: move.move_type in ["in_invoice", "in_refund", "in_receipt"]
            and move.company_id.analytic_distribution_validation_enabled
        )
        for move in vendor_bills:
            # sections, subsections and notes are descriptive rows, without amount or account: nothing to distribute
            for line in move.invoice_line_ids.filtered(lambda invoice_line: invoice_line.display_type == "product"):
                if not line.analytic_distribution:
                    raise ValidationError(self.env._("Analytic distribution is required for all invoice lines."))
                analytic_distribution = line.analytic_distribution
                total_percentage = 0.0

                for key, value in analytic_distribution.items():
                    # Validate the key has exactly three numbers
                    numbers = key.split(",")
                    if len(numbers) != 3:
                        raise ValidationError(
                            self.env._(
                                "Invalid distribution, all distribution lines need to have: Location, Department and Line of Business."
                            )
                        )

                    try:
                        percentage = float(value)
                        total_percentage += percentage
                    except ValueError as err:
                        raise ValidationError(
                            self.env._("Invalid value in analytic distribution: %s. It must be a number.") % value
                        ) from err

                # Check if the total percentage adds up to 100
                if total_percentage != 100.0:  # Allowing small floating-point errors
                    raise ValidationError(
                        self.env._("The total percentage in analytic distribution must add up to 100. Found: %s.")
                        % total_percentage
                    )

        return res
