# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestProductReplenishReference(TransactionCase):
    """Câmpul "Grupare" (stock.reference) din wizard-ul de reaprovizionare produs,
    reintrodus în 19.0 în locul lui `procurement.group`, cu grupare zilnică automată.
    """

    def setUp(self):
        super().setUp()
        self.warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)

        self.source_location = self.env["stock.location"].create(
            {
                "name": "Grupare source location",
                "location_id": self.warehouse.view_location_id.id,
                "usage": "internal",
            }
        )
        self.route = self.env["stock.route"].create(
            {
                "name": "Test pull route (grupare)",
                "rule_ids": [
                    Command.create(
                        {
                            "name": "Pull from grupare source location",
                            "location_src_id": self.source_location.id,
                            "location_dest_id": self.warehouse.lot_stock_id.id,
                            "company_id": self.env.company.id,
                            "action": "pull",
                            "auto": "manual",
                            "picking_type_id": self.warehouse.int_type_id.id,
                        }
                    )
                ],
            }
        )
        self.product_a = self.env["product.product"].create(
            {"name": "Test grupare A", "is_storable": True, "route_ids": [Command.set([self.route.id])]}
        )
        self.product_b = self.env["product.product"].create(
            {"name": "Test grupare B", "is_storable": True, "route_ids": [Command.set([self.route.id])]}
        )

    def _replenish(self, product, quantity=5.0):
        wizard = (
            self.env["product.replenish"]
            .with_context(default_product_id=product.id)
            .create(
                {
                    "product_id": product.id,
                    "product_tmpl_id": product.product_tmpl_id.id,
                    "uom_id": product.uom_id.id,
                    "quantity": quantity,
                    "warehouse_id": self.warehouse.id,
                    "route_id": self.route.id,
                }
            )
        )
        wizard.launch_replenishment()
        return wizard

    def test_daily_reference_is_auto_filled(self):
        wizard = self._replenish(self.product_a)
        self.assertTrue(wizard.reference_id, "Wizard-ul ar trebui să completeze singur referința zilnică")
        self.assertIn(self.warehouse.code or self.warehouse.name, wizard.reference_id.name)

    def test_same_day_same_warehouse_shares_reference_and_picking(self):
        """Două reaprovizionări, produse diferite, aceeași zi, același depozit
        -> aceeași referință și, prin ea, același stock.picking."""
        wizard_a = self._replenish(self.product_a)
        wizard_b = self._replenish(self.product_b)

        self.assertEqual(
            wizard_a.reference_id,
            wizard_b.reference_id,
            "Aceeași zi + același depozit ar trebui să folosească aceeași grupare",
        )

        move_a = self.env["stock.move"].search([("product_id", "=", self.product_a.id)], limit=1)
        move_b = self.env["stock.move"].search([("product_id", "=", self.product_b.id)], limit=1)
        self.assertTrue(move_a, "Reaprovizionarea produsului A ar trebui să genereze o mutare")
        self.assertTrue(move_b, "Reaprovizionarea produsului B ar trebui să genereze o mutare")
        self.assertIn(wizard_a.reference_id, move_a.reference_ids)
        self.assertIn(wizard_b.reference_id, move_b.reference_ids)

        self.assertTrue(move_a.picking_id, "Mutarea A ar trebui asignată pe un stock.picking")
        self.assertTrue(move_b.picking_id, "Mutarea B ar trebui asignată pe un stock.picking")
        self.assertEqual(
            move_a.picking_id,
            move_b.picking_id,
            "Cele două reaprovizionări din aceeași zi ar trebui unite pe un singur document",
        )

    def test_different_warehouses_get_different_reference(self):
        other_warehouse = self.env["stock.warehouse"].create({"name": "Alt depozit grupare", "code": "AGR"})
        wizard_a = self._replenish(self.product_a)

        wizard_other = (
            self.env["product.replenish"]
            .with_context(default_product_id=self.product_a.id)
            .create(
                {
                    "product_id": self.product_a.id,
                    "product_tmpl_id": self.product_a.product_tmpl_id.id,
                    "uom_id": self.product_a.uom_id.id,
                    "quantity": 1.0,
                    "warehouse_id": other_warehouse.id,
                }
            )
        )
        wizard_other._onchange_warehouse_id_reference()

        self.assertNotEqual(
            wizard_a.reference_id,
            wizard_other.reference_id,
            "Depozite diferite nu ar trebui să împartă aceeași grupare zilnică",
        )

    def test_duplicate_replenish_same_day_same_product_is_blocked(self):
        wizard_a = self._replenish(self.product_a)
        move_a = self.env["stock.move"].search([("product_id", "=", self.product_a.id)], limit=1)
        # Simulăm finalizarea mutării, fără a rula tot fluxul de disponibilitate de stoc.
        move_a.write({"state": "done"})

        wizard_repeat = (
            self.env["product.replenish"]
            .with_context(default_product_id=self.product_a.id)
            .create(
                {
                    "product_id": self.product_a.id,
                    "product_tmpl_id": self.product_a.product_tmpl_id.id,
                    "uom_id": self.product_a.uom_id.id,
                    "quantity": 3.0,
                    "warehouse_id": self.warehouse.id,
                    "route_id": self.route.id,
                    "reference_id": wizard_a.reference_id.id,
                }
            )
        )
        with self.assertRaises(UserError):
            wizard_repeat.launch_replenishment()

        # Un alt produs, aceeași grupare, nu trebuie blocat.
        wizard_b = self._replenish(self.product_b)
        self.assertTrue(wizard_b.reference_id)

    def _setup_company_warehouse(self, company, code):
        """Depozit cu codul dat în compania dată, cu rută de tragere validă."""
        env = self.env(context=dict(self.env.context, allowed_company_ids=[company.id]))
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse.code = code
        source = env["stock.location"].create(
            {
                "name": f"Sursă {company.name}",
                "location_id": warehouse.view_location_id.id,
                "usage": "internal",
            }
        )
        route = env["stock.route"].create(
            {
                "name": f"Rută tragere {company.name}",
                "company_id": company.id,
                "rule_ids": [
                    Command.create(
                        {
                            "name": f"Tragere {company.name}",
                            "location_src_id": source.id,
                            "location_dest_id": warehouse.lot_stock_id.id,
                            "company_id": company.id,
                            "action": "pull",
                            "auto": "manual",
                            "picking_type_id": warehouse.int_type_id.id,
                        }
                    )
                ],
            }
        )
        return warehouse, route

    def _replenish_in_company(self, company, warehouse, route, product, quantity=2.0):
        env = self.env(
            context=dict(self.env.context, allowed_company_ids=[company.id, *(self.env.companies - company).ids])
        )
        wizard = (
            env["product.replenish"]
            .with_company(company)
            .with_context(default_product_id=product.id)
            .create(
                {
                    "product_id": product.id,
                    "product_tmpl_id": product.product_tmpl_id.id,
                    "uom_id": product.uom_id.id,
                    "quantity": quantity,
                    "warehouse_id": warehouse.id,
                    "route_id": route.id,
                }
            )
        )
        wizard.launch_replenishment()
        return wizard

    def test_same_warehouse_code_in_other_company_is_not_blocked(self):
        """Issue #4119: codul depozitului e unic doar în companie. O reaprovizionare
        finalizată în compania A nu trebuie să blocheze prima reaprovizionare
        a aceluiași produs în compania B, într-un depozit cu același cod."""
        company_a = self.env.company
        company_b = self.env["res.company"].create({"name": "Companie B grupare"})
        self.env.user.company_ids |= company_b
        self.env = self.env(context=dict(self.env.context, allowed_company_ids=[company_a.id, company_b.id]))

        warehouse_a, route_a = self._setup_company_warehouse(company_a, "ACX")
        warehouse_b, route_b = self._setup_company_warehouse(company_b, "ACX")
        product = self.env["product.product"].create(
            {
                "name": "Produs comun grupare",
                "is_storable": True,
                "company_id": False,
                "route_ids": [Command.set([route_a.id, route_b.id])],
            }
        )

        wizard_a = self._replenish_in_company(company_a, warehouse_a, route_a, product)
        move_a = self.env["stock.move"].search(
            [("product_id", "=", product.id), ("company_id", "=", company_a.id)], limit=1
        )
        self.assertTrue(move_a, "Reaprovizionarea în A ar trebui să genereze o mutare")
        move_a.write({"state": "done"})

        wizard_b = self._replenish_in_company(company_b, warehouse_b, route_b, product)
        self.assertNotEqual(
            wizard_a.reference_id,
            wizard_b.reference_id,
            "Depozite cu același cod din companii diferite nu trebuie să împartă gruparea zilnică",
        )
        move_b = self.env["stock.move"].search(
            [("product_id", "=", product.id), ("company_id", "=", company_b.id)], limit=1
        )
        self.assertTrue(move_b, "Reaprovizionarea în B ar trebui să genereze o mutare")
        self.assertIn(wizard_b.reference_id, move_b.reference_ids)

    def test_manual_reference_with_other_warehouse_move_is_not_blocked(self):
        """O grupare aleasă manual, care conține deja o mutare finalizată din alt
        depozit, nu blochează reaprovizionarea aceluiași produs în acest depozit."""
        other_warehouse = self.env["stock.warehouse"].create({"name": "Depozit grupare 2", "code": "AG2"})
        other_source = self.env["stock.location"].create(
            {"name": "Sursă depozit 2", "location_id": other_warehouse.view_location_id.id, "usage": "internal"}
        )
        other_route = self.env["stock.route"].create(
            {
                "name": "Rută tragere depozit 2",
                "rule_ids": [
                    Command.create(
                        {
                            "name": "Tragere depozit 2",
                            "location_src_id": other_source.id,
                            "location_dest_id": other_warehouse.lot_stock_id.id,
                            "company_id": self.env.company.id,
                            "action": "pull",
                            "auto": "manual",
                            "picking_type_id": other_warehouse.int_type_id.id,
                        }
                    )
                ],
            }
        )
        self.product_a.route_ids |= other_route
        wizard_other = self._replenish_in_company(self.env.company, other_warehouse, other_route, self.product_a)
        move_other = self.env["stock.move"].search(
            [("product_id", "=", self.product_a.id), ("location_dest_id", "=", other_warehouse.lot_stock_id.id)],
            limit=1,
        )
        move_other.write({"state": "done"})

        wizard = (
            self.env["product.replenish"]
            .with_context(default_product_id=self.product_a.id)
            .create(
                {
                    "product_id": self.product_a.id,
                    "product_tmpl_id": self.product_a.product_tmpl_id.id,
                    "uom_id": self.product_a.uom_id.id,
                    "quantity": 1.0,
                    "warehouse_id": self.warehouse.id,
                    "route_id": self.route.id,
                    "reference_id": wizard_other.reference_id.id,
                }
            )
        )
        wizard.launch_replenishment()
        move = self.env["stock.move"].search(
            [("product_id", "=", self.product_a.id), ("location_dest_id", "=", self.warehouse.lot_stock_id.id)],
            limit=1,
        )
        self.assertTrue(move, "Mutarea din alt depozit nu trebuie să blocheze reaprovizionarea acestui depozit")
