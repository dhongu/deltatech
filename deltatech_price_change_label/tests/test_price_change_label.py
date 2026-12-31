# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPriceChangeLabel(TransactionCase):
    def test_label_lines_from_document(self):
        product = self.env["product.template"].create({"name": "Test label", "list_price": 100})
        product.list_price = 110
        change = self.env["product.price.change"].create({"type": "log"})
        change.action_load_price_changes()
        action = change.action_print_labels()
        wizard = (
            self.env["product.product.label"]
            .with_context(**action["context"])
            .create({"layout_id": self.env.ref("deltatech_product_labels.report_product_product_label").id})
        )
        self.assertEqual(wizard.label_lines.product_id, product.product_variant_id)

    def test_shelf_label_prints_pricelist_currency(self):
        company_currency = self.env.company.currency_id
        currency = (
            self.env["res.currency"]
            .with_context(active_test=False)
            .search([("id", "!=", company_currency.id), ("symbol", "!=", company_currency.symbol)], limit=1)
        )
        currency.active = True
        product = self.env["product.product"].create({"name": "Shelf currency", "list_price": 100, "taxes_id": False})
        pricelist = self.env["product.pricelist"].create(
            {
                "name": "Foreign currency pricelist",
                "currency_id": currency.id,
                "item_ids": [
                    (
                        0,
                        0,
                        {
                            "applied_on": "0_product_variant",
                            "product_id": product.id,
                            "compute_price": "fixed",
                            "fixed_price": 25,
                        },
                    )
                ],
            }
        )
        wizard = (
            self.env["product.product.label"]
            .with_context(active_model="product.product", active_ids=product.ids)
            .create({"pricelist_id": pricelist.id})
        )
        line = wizard.label_lines
        self.assertEqual(line.currency_id, currency)
        self.assertEqual(line.price_incl, 25)

        html, _format = self.env["ir.actions.report"]._render_qweb_html(
            "deltatech_price_change_label.shelf_label", wizard.ids
        )
        html = html.decode()
        self.assertIn(currency.symbol, html)
        self.assertNotIn(company_currency.symbol, html)

    def _create_pricelist_change(self, product, pricelists, new_price=40):
        """A confirmed 'In pricelist' price change, one line for each pricelist"""
        change = self.env["product.price.change"].create(
            {
                "type": "pricelist",
                "default_pricelist_id": pricelists[0].id,
                "line_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "pricelist_id": pricelist.id,
                            "old_price": 100,
                            "new_price": new_price,
                        }
                    )
                    for pricelist in pricelists
                ],
            }
        )
        change.action_confirm()
        return change

    def _open_wizard(self, change, **vals):
        action = change.action_print_labels()
        return self.env["product.product.label"].with_context(**action["context"]).create(vals)

    def test_labels_keep_document_pricelist(self):
        product = self.env["product.product"].create({"name": "Test pricelist label", "list_price": 100})
        pricelist = self.env["product.pricelist"].create({"name": "Test label pricelist"})
        change = self._create_pricelist_change(product, pricelist)
        self.assertEqual(pricelist._get_product_price(product, quantity=1), 40)

        wizard = self._open_wizard(change)
        self.assertEqual(wizard.pricelist_id, pricelist)
        self.assertFalse(wizard.pricelist_required)
        self.assertEqual(wizard.label_lines.price, 40)

    def test_several_pricelists_require_a_choice(self):
        product = self.env["product.product"].create({"name": "Test pricelists label", "list_price": 100})
        pricelists = self.env["product.pricelist"].create([{"name": "Test label A"}, {"name": "Test label B"}])
        change = self._create_pricelist_change(product, pricelists)

        wizard = self._open_wizard(change)
        self.assertFalse(wizard.pricelist_id)
        self.assertTrue(wizard.pricelist_required)
        with self.assertRaises(UserError):
            wizard.print_labels()

        wizard.pricelist_id = pricelists[1]
        self.assertEqual(wizard.label_lines.price, 40)
