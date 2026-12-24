# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.fields import Command
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestPriceWithoutTaxTour(HttpCase):
    def test_variant_change(self):
        website = self.env["website"].get_current_website()
        website.show_line_subtotals_tax_selection = "tax_included"
        tax = self.env["account.tax"].create(
            {
                "name": "TVA 21% tour",
                "type_tax_use": "sale",
                "amount": 21,
                "price_include_override": "tax_excluded",
                "company_id": website.company_id.id,
            }
        )
        attribute = self.env["product.attribute"].create(
            {
                "name": "Size",
                "value_ids": [Command.create({"name": "Small"}), Command.create({"name": "Large"})],
            }
        )
        template = self.env["product.template"].create(
            {
                "name": "Price without tax tour",
                "list_price": 100.0,
                "website_published": True,
                "taxes_id": [Command.set(tax.ids)],
                "attribute_line_ids": [
                    Command.create({"attribute_id": attribute.id, "value_ids": [Command.set(attribute.value_ids.ids)]})
                ],
            }
        )
        template.attribute_line_ids.product_template_value_ids[1].price_extra = 100.0
        # no pricelist: the expected amounts must not depend on the data of the database
        self.env["product.pricelist"].search([]).action_archive()

        self.start_tour(template.website_url, "deltatech_website_price_without_tax_variant")
