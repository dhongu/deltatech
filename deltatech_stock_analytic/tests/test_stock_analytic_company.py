from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestStockAnalyticCompany(TransactionCase):
    """STOCKANALYTIC-003: analytic lines take the company of the move (#3589)."""

    def test_lines_use_move_company(self):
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
        product = self.env["product.product"].create({"name": "Company B product", "type": "consu"})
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
                    "price_unit": 10,
                    "location_id": loc_src.id,
                    "location_dest_id": loc_dst.id,
                }
            )
        )
        self.assertEqual(env_a.company, company_a)
        move._create_location_analytic_lines()
        self.assertEqual(len(move.location_analytic_line_ids), 2)
        self.assertEqual(move.location_analytic_line_ids.company_id, company_b)
