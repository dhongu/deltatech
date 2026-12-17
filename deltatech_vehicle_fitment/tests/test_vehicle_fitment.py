# © 2026 Terrabit
# See README.rst file on the addons root folder for license details

from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestVehicleFitment(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.combine = cls.env["vehicle.type"].create({"name": "VF Combine harvester"})
        cls.case = cls.env["vehicle.brand"].create({"name": "VF Case IH"})
        cls.claas = cls.env["vehicle.brand"].create({"name": "VF Claas"})
        cls.axial = cls.env["vehicle.series"].create(
            {"name": "Axial-Flow 20", "brand_id": cls.case.id, "type_id": cls.combine.id}
        )
        engine = cls.env["vehicle.attribute"].create(
            {"name": "Engine", "value_ids": [(0, 0, {"name": "CDC 8.3"}), (0, 0, {"name": "FPT 10.3"})]}
        )
        cls.cdc, cls.fpt = engine.value_ids
        cls.m7120 = cls.env["vehicle.model"].create(
            {
                "name": "Axial-Flow 7120",
                "series_id": cls.axial.id,
                "year_from": 2008,
                "year_to": 2013,
                "attribute_value_ids": [(6, 0, cls.cdc.ids)],
            }
        )
        cls.m8120 = cls.env["vehicle.model"].create(
            {"name": "Axial-Flow 8120", "series_id": cls.axial.id, "year_from": 2008, "year_to": 2013}
        )
        cls.m6140 = cls.env["vehicle.model"].create(
            {"name": "Axial-Flow 6140", "brand_id": cls.case.id, "year_from": 2014}
        )
        cls.lexion = cls.env["vehicle.model"].create({"name": "Lexion 580", "brand_id": cls.claas.id})

        Product = cls.env["product.template"]
        cls.p_model = Product.create({"name": "Sieve 7120"})
        cls.p_series = Product.create({"name": "Rasp bar Axial-Flow"})
        cls.p_brand = Product.create({"name": "Case IH filter"})
        cls.p_engine = Product.create({"name": "FPT injector"})
        cls.p_old = Product.create({"name": "Seal before 2005"})
        cls.p_universal = Product.create({"name": "Grease", "vehicle_universal": True})
        cls.p_claas = Product.create({"name": "Claas knife"})
        Fitment = cls.env["vehicle.fitment"]
        Fitment.create({"product_tmpl_id": cls.p_model.id, "model_id": cls.m7120.id, "year_from": 0, "year_to": 0})
        Fitment.create({"product_tmpl_id": cls.p_series.id, "series_id": cls.axial.id})
        Fitment.create({"product_tmpl_id": cls.p_brand.id, "brand_id": cls.case.id})
        Fitment.create(
            {
                "product_tmpl_id": cls.p_engine.id,
                "series_id": cls.axial.id,
                "attribute_value_ids": [(6, 0, cls.fpt.ids)],
            }
        )
        Fitment.create({"product_tmpl_id": cls.p_old.id, "brand_id": cls.case.id, "year_to": 2005})
        Fitment.create({"product_tmpl_id": cls.p_claas.id, "model_id": cls.lexion.id})
        cls.products = (
            cls.p_model | cls.p_series | cls.p_brand | cls.p_engine | cls.p_old | cls.p_universal | cls.p_claas
        )

    def _fit(self, field, record):
        return self.env["product.template"].search([("id", "in", self.products.ids), (field, "in", record.ids)])

    def test_hierarchy_filled_from_model(self):
        fitment = self.p_model.vehicle_fitment_ids
        self.assertEqual(fitment.brand_id, self.case)
        self.assertEqual(fitment.series_id, self.axial)
        self.assertEqual(fitment.level, "model")
        self.assertEqual(self.p_series.vehicle_fitment_ids.level, "series")
        self.assertEqual(self.p_brand.vehicle_fitment_ids.level, "brand")
        self.assertEqual(self.m7120.complete_name, "VF Case IH Axial-Flow 7120 (2008–2013)")

    def test_fit_model(self):
        # model, series and brand level fitments; the FPT engine and the pre-2005 seal do not fit
        self.assertEqual(self._fit("vehicle_fit_model_id", self.m7120), self.p_model | self.p_series | self.p_brand)
        # 8120 has no engine recorded, so the engine-restricted part is still shown
        self.assertEqual(self._fit("vehicle_fit_model_id", self.m8120), self.p_series | self.p_brand | self.p_engine)
        # 6140 is outside the series and built from 2014
        self.assertEqual(self._fit("vehicle_fit_model_id", self.m6140), self.p_brand)

    def test_fit_series_and_brand(self):
        self.assertEqual(
            self._fit("vehicle_fit_series_id", self.axial),
            self.p_model | self.p_series | self.p_brand | self.p_engine | self.p_old,
        )
        self.assertEqual(self._fit("vehicle_fit_brand_id", self.claas), self.p_claas)

    def test_fit_without_vehicle(self):
        # "= False" on the search fields means products without any fitment, not an error
        Product = self.env["product.template"]
        for field in ("vehicle_fit_brand_id", "vehicle_fit_series_id", "vehicle_fit_model_id"):
            found = Product.search([("id", "in", self.products.ids), (field, "=", False)])
            self.assertEqual(found, self.p_universal, field)
        found = Product.search(
            [("id", "in", self.products.ids), ("vehicle_fit_brand_id", "in", [False, self.claas.id])]
        )
        self.assertEqual(found, self.p_universal | self.p_claas)
        # text typed in the product search bar
        found = Product.search([("id", "in", self.products.ids), ("vehicle_fit_model_id", "ilike", "Lexion 580")])
        self.assertEqual(found, self.p_claas)

    def test_vehicle_domain_universal(self):
        Product = self.env["product.template"]
        found = Product.search([("id", "in", self.products.ids)] + list(Product._vehicle_domain(self.lexion)))
        self.assertEqual(found, self.p_claas | self.p_universal)

    def test_counts(self):
        self.assertEqual(self.m7120.product_count, 3)
        self.assertEqual(self.case.model_count, 3)
        self.assertEqual(self.p_model.vehicle_fitment_count, 1)
        # brand and series counts are grouped queries; they must match the Parts lists
        brands = self.case | self.claas
        self.assertEqual(brands.mapped("product_count"), [5, 1])
        self.assertEqual(self.case.product_count, len(self._fit("vehicle_fit_brand_id", self.case)))
        self.assertEqual(self.axial.product_count, len(self._fit("vehicle_fit_series_id", self.axial)))
        self.p_old.active = False
        self.case.invalidate_recordset(["product_count"])
        self.axial.invalidate_recordset(["product_count"])
        self.assertEqual(self.case.product_count, 4)
        self.assertEqual(self.axial.product_count, 4)

    def test_vehicles_button_on_the_variant_form(self):
        # the variant form inherits the Vehicles button of the template form
        action = self.p_model.product_variant_id.action_view_vehicle_fitments()
        self.assertEqual(action["domain"], [("product_tmpl_id", "=", self.p_model.id)])
        arch = self.env["product.product"].get_view(self.env.ref("product.product_normal_form_view").id, "form")["arch"]
        self.assertIn("action_view_vehicle_fitments", arch)

    def test_constraints(self):
        with self.assertRaises(ValidationError):
            self.env["vehicle.fitment"].create(
                {"product_tmpl_id": self.p_claas.id, "brand_id": self.claas.id, "series_id": self.axial.id}
            )
        with self.assertRaises(ValidationError):
            self.env["vehicle.model"].create(
                {"name": "Bad", "brand_id": self.case.id, "year_from": 2015, "year_to": 2010}
            )
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.env["vehicle.fitment"].create({"product_tmpl_id": self.p_brand.id, "brand_id": self.case.id})
