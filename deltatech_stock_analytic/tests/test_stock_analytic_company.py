from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestStockAnalyticCompany(TransactionCase):
    """STOCKANALYTIC-003: analytic lines take the company of the move (#3589)."""

    def test_lines_use_move_company(self):
        self._check_move_company(price_unit=10)

    def test_amount_uses_standard_price_of_move_company(self):
        """Without price_unit on the move, the cost of the move company is used (#3589)."""
        lines = self._check_move_company(price_unit=0, standard_prices=(3.0, 7.0))
        self.assertEqual(sorted(lines.mapped("amount")), [-14.0, 14.0], "2 units x 7 (company B), not x 3")

    def _check_move_company(self, price_unit, standard_prices=None):
        company_a = self.env.company
        company_b = self.env["res.company"].create({"name": "Analytic company B"})
        self.env.user.company_ids |= company_b
        env_a = self.env["stock.move"].with_context(allowed_company_ids=[company_a.id, company_b.id]).env
        plan = self.env["account.analytic.plan"].create({"name": "Plan B"})
        accounts = self.env["account.analytic.account"].create(
            [
                {"name": "Src B", "plan_id": plan.id, "company_id": company_b.id},
                {"name": "Dst B", "plan_id": plan.id, "company_id": company_b.id},
            ]
        )
        loc_src, loc_dst = self.env["stock.location"].create(
            [
                {"name": "Src B", "usage": "internal", "company_id": company_b.id, "analytic_id": accounts[0].id},
                {"name": "Dst B", "usage": "internal", "company_id": company_b.id, "analytic_id": accounts[1].id},
            ]
        )
        # shared product: other modules (deltatech_product_category) default it to the current company
        product = self.env["product.product"].create(
            {"name": "Company B product", "type": "consu", "company_id": False}
        )
        if standard_prices:
            product.with_company(company_a).standard_price = standard_prices[0]
            product.with_company(company_b).standard_price = standard_prices[1]
        move = (
            env_a["stock.move"]
            .with_company(company_a)
            .create(
                {
                    "company_id": company_b.id,
                    "product_id": product.id,
                    "product_uom": product.uom_id.id,
                    "product_uom_qty": 2,
                    "quantity": 2,
                    "price_unit": price_unit,
                    "location_id": loc_src.id,
                    "location_dest_id": loc_dst.id,
                }
            )
        )
        self.assertEqual(env_a.company, company_a)
        move._create_location_analytic_lines()
        self.assertEqual(len(move.location_analytic_line_ids), 2)
        self.assertEqual(move.location_analytic_line_ids.company_id, company_b)
        return move.location_analytic_line_ids
