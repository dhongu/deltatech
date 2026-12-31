from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestMrpValidationDate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        # Produs finit + componentă (depozitabile)
        cls.finished_product = cls.env["product.product"].create({"name": "Finished Product", "is_storable": True})
        cls.component = cls.env["product.product"].create(
            {"name": "Component", "is_storable": True, "standard_price": 10.0}
        )

        # Listă de materiale
        cls.bom = cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.finished_product.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "normal",
                "bom_line_ids": [(0, 0, {"product_id": cls.component.id, "product_qty": 2.0})],
            }
        )

    def _create_production(self):
        production = self.env["mrp.production"].create(
            {
                "product_id": self.finished_product.id,
                "bom_id": self.bom.id,
                "product_qty": 1.0,
            }
        )
        production.action_confirm()
        return production

    def test_validation_date_set_on_mark_done(self):
        """La finalizare (button_mark_done) data de validare devine ziua curentă."""
        production = self._create_production()
        self.assertFalse(production.validation_date)

        production.qty_producing = production.product_qty
        production.with_context(skip_consumption=True).button_mark_done()

        self.assertEqual(production.state, "done")
        self.assertEqual(production.validation_date, fields.Date.context_today(production))

    def test_validation_date_empty_before_done(self):
        """Cât timp comanda nu e finalizată, data de validare rămâne goală."""
        production = self._create_production()
        self.assertFalse(production.validation_date)
        self.assertNotEqual(production.state, "done")

    def test_validation_date_empty_when_wizard_returned(self):
        """MRPDATE-001: a pre-completion wizard leaves the order unfinished, without a validation date"""
        production = self._create_production()
        production.product_qty = 2.0
        production.qty_producing = 1.0
        action = production.with_context(skip_consumption=True).button_mark_done()

        self.assertIsInstance(action, dict)
        self.assertEqual(action.get("res_model"), "mrp.production.backorder")
        self.assertNotEqual(production.state, "done")
        self.assertFalse(production.validation_date)

    def test_validation_date_set_only_on_done_part(self):
        """After the backorder wizard is confirmed, the done order gets the date and the backorder does not"""
        production = self._create_production()
        production.product_qty = 2.0
        production.qty_producing = 1.0
        action = production.with_context(skip_consumption=True).button_mark_done()
        self.env[action["res_model"]].with_context(**action["context"]).create({}).action_backorder()

        backorder = production.production_group_id.production_ids - production
        self.assertEqual(production.state, "done")
        self.assertEqual(production.validation_date, fields.Date.context_today(production))
        self.assertEqual(len(backorder), 1)
        self.assertFalse(backorder.validation_date)

    def test_validation_date_not_copied(self):
        """The duplicate of a done order is not finished: it has no validation date"""
        production = self._create_production()
        production.qty_producing = production.product_qty
        production.with_context(skip_consumption=True).button_mark_done()
        self.assertTrue(production.validation_date)

        self.assertFalse(production.copy().validation_date)

    def test_validation_date_cleared_on_reset_to_progress(self):
        """A reopened order loses the date, its backorder has none and finishing it again sets today's date"""
        production = self._create_production()
        production.product_qty = 2.0
        production.qty_producing = 2.0
        production.with_context(skip_consumption=True).button_mark_done()
        production.validation_date = "2020-01-01"

        production.action_reset_to_progress()
        self.assertNotEqual(production.state, "done")
        self.assertFalse(production.validation_date)

        production.qty_producing = 1.0
        action = production.with_context(skip_consumption=True).button_mark_done()
        self.env[action["res_model"]].with_context(**action["context"]).create({}).action_backorder()
        backorder = production.production_group_id.production_ids - production
        self.assertEqual(production.validation_date, fields.Date.context_today(production))
        self.assertEqual(len(backorder), 1)
        self.assertFalse(backorder.validation_date)
