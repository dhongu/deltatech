# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Screenshots for the consultant sheet "Parts compatibility with vehicles", generated
# during the tests, in Romanian (the sheet) and English (readme/USAGE.md), on the test
# company "Demo Piese Agricole SRL".
#
# Vehicle catalog: Case IH Axial-Flow combines (Axial-Flow 20 series, with the engine as
# an attribute), the Case IH Magnum 335 tractor, the Claas Lexion 480 combine and the
# Peugeot 2008 II car (body type as an attribute), for car mats. Parts are linked at
# model, series or brand level, from different sources, some not verified yet.
#
# Run:
#   ./odoo/odoo-bin -c odoo.conf -d <db> --without-demo=True \
#       -i deltatech_vehicle_fitment,deltatech_doc_screenshots \
#       --test-tags=/deltatech_vehicle_fitment:TestVehicleFitmentScreenshots --stop-after-init
import unittest

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

OPEN_VEHICLE_TAB = (
    "(() => { const tab = document.querySelector(\".o_notebook_headers .nav-link[name='vehicle_fitment']\");"
    " if (tab) { tab.click(); } })()"
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestVehicleFitmentScreenshots(ScreenshotCase or TransactionCase):
    screenshots_module = "deltatech_vehicle_fitment"

    @classmethod
    def _tr(cls, record, ro, en, field="name"):
        record.update_field_translations(field, {"ro_RO": ro, "en_US": en})

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots is not available")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Piese Agricole SRL")
        env = cls.env

        Type = env["vehicle.type"]
        combine = Type.create({"name": "Combine harvester", "sequence": 1})
        cls._tr(combine, "Combină", "Combine harvester")
        tractor = Type.create({"name": "Tractor", "sequence": 2})
        car = Type.create({"name": "Passenger car", "sequence": 3})
        cls._tr(car, "Autoturism", "Passenger car")

        Attribute = env["vehicle.attribute"]
        engine = Attribute.create(
            {"name": "Engine", "value_ids": [Command.create({"name": "CDC 8.3"}), Command.create({"name": "FPT 10.3"})]}
        )
        cls._tr(engine, "Motor", "Engine")
        cdc, fpt = engine.value_ids
        body = Attribute.create({"name": "Body type", "value_ids": [Command.create({"name": "SUV"})]})
        cls._tr(body, "Caroserie", "Body type")

        Brand = env["vehicle.brand"]
        cls.case = Brand.create(
            {
                "name": "Case IH",
                "type_ids": [Command.set((combine | tractor).ids)],
                "alias_names": "CASE-IH, INTERNATIONAL",
            }
        )
        claas = Brand.create({"name": "Claas", "type_ids": [Command.set(combine.ids)]})
        peugeot = Brand.create({"name": "Peugeot", "type_ids": [Command.set(car.ids)]})

        Series = env["vehicle.series"]
        axial = Series.create(
            {
                "name": "Axial-Flow 20",
                "brand_id": cls.case.id,
                "type_id": combine.id,
                "year_from": 2008,
                "year_to": 2013,
            }
        )
        Series.create(
            {
                "name": "Axial-Flow 40",
                "brand_id": cls.case.id,
                "type_id": combine.id,
                "year_from": 2014,
                "year_to": 2019,
            }
        )
        lexion = Series.create({"name": "Lexion 400", "brand_id": claas.id, "type_id": combine.id, "year_from": 1996})
        p2008 = Series.create({"name": "2008", "brand_id": peugeot.id, "type_id": car.id})

        Model = env["vehicle.model"]
        cls.m7120 = Model.create(
            {
                "name": "Axial-Flow 7120",
                "series_id": axial.id,
                "year_from": 2008,
                "year_to": 2013,
                "attribute_value_ids": [Command.set(cdc.ids)],
            }
        )
        m8120 = Model.create(
            {
                "name": "Axial-Flow 8120",
                "series_id": axial.id,
                "year_from": 2008,
                "year_to": 2013,
                "attribute_value_ids": [Command.set(fpt.ids)],
            }
        )
        Model.create({"name": "Axial-Flow 9120", "series_id": axial.id, "year_from": 2008, "year_to": 2013})
        Model.create(
            {"name": "Magnum 335", "brand_id": cls.case.id, "type_id": tractor.id, "year_from": 2008, "year_to": 2013}
        )
        lexion480 = Model.create({"name": "Lexion 480", "series_id": lexion.id, "year_from": 1998, "year_to": 2004})
        p2008ii = Model.create(
            {
                "name": "2008 II",
                "series_id": p2008.id,
                "year_from": 2019,
                "attribute_value_ids": [Command.set(body.value_ids.ids)],
            }
        )

        Product = env["product.template"]

        def product(ro, en, code, price, **vals):
            # price in RON: without a company the product takes the main company currency
            vals.setdefault("company_id", env.company.id)
            rec = Product.create({"name": ro, "default_code": code, "list_price": price, "type": "consu", **vals})
            cls._tr(rec, ro, en)
            return rec

        sieve = product("Sită inferioară combină", "Lower sieve", "87343262", 4850.0)
        cls.belt = product("Curea variator bătător", "Rotor variator belt", "84067991", 1260.0)
        rasp = product("Bară bătător", "Rasp bar", "86629484", 690.0)
        oil_filter = product("Filtru ulei motor", "Engine oil filter", "84475551", 145.0)
        injector = product("Injector FPT 10.3", "FPT 10.3 injector", "504389548", 2380.0)
        knife = product("Cuțit tocător", "Chopper knife", "0007550240", 98.0)
        mats = product("Covorașe auto Peugeot 2008 II", "Car mats Peugeot 2008 II", "906640", 249.0)
        product("Vaselină universală 400 g", "Multi-purpose grease 400 g", "VAS-400", 32.0, vehicle_universal=True)

        Fitment = env["vehicle.fitment"]
        Fitment.create({"product_tmpl_id": sieve.id, "model_id": cls.m7120.id, "verified": True})
        Fitment.create({"product_tmpl_id": cls.belt.id, "model_id": cls.m7120.id, "verified": True})
        Fitment.create({"product_tmpl_id": cls.belt.id, "model_id": m8120.id, "source": "supplier", "verified": True})
        Fitment.create(
            {
                "product_tmpl_id": cls.belt.id,
                "series_id": lexion.id,
                "source": "oem",
            }
        )
        Fitment.create({"product_tmpl_id": rasp.id, "series_id": axial.id, "source": "supplier", "verified": True})
        Fitment.create({"product_tmpl_id": oil_filter.id, "brand_id": cls.case.id, "year_from": 2008, "source": "oem"})
        Fitment.create(
            {
                "product_tmpl_id": injector.id,
                "series_id": axial.id,
                "attribute_value_ids": [Command.set(fpt.ids)],
                "source": "name",
            }
        )
        Fitment.create({"product_tmpl_id": knife.id, "model_id": lexion480.id, "source": "category"})
        Fitment.create({"product_tmpl_id": mats.id, "model_id": p2008ii.id, "source": "name"})

        cls.act_fitment = env.ref("deltatech_vehicle_fitment.action_vehicle_fitment").id
        cls.act_settings = env.ref("sale.action_sale_config_settings").id
        env.flush_all()

    def _shots(self):
        shots = [
            # 1. the brand, with its series and the Models / Parts buttons
            {
                "url": f"id={self.case.id}&model=vehicle.brand&view_type=form",
                "name": "01_marca_serii.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": [
                    "div[name='alias_names']",
                    "div[name='series_ids'] .o_list_renderer",
                    "button[name='action_view_products']",
                ],
            },
            # 2. the model: series, production years and engine
            {
                "url": f"id={self.m7120.id}&model=vehicle.model&view_type=form",
                "name": "02_model_vehicul.png",
                "wait": ".o_form_view",
                "settle": 2000,
                "highlight": [
                    "div[name='series_id']",
                    "div[name='year_from']",
                    "div[name='year_to']",
                    "div[name='attribute_value_ids']",
                ],
            },
            # 3. the product, Vehicles tab: fitments at model and series level
            {
                "url": f"id={self.belt.id}&model=product.template&view_type=form",
                "name": "03_produs_vehicule.png",
                "wait": ".o_form_view",
                "eval": OPEN_VEHICLE_TAB,
                "eval_wait": 1200,
                "settle": 2000,
                "highlight": ["div[name='vehicle_universal']", "div[name='vehicle_fitment_ids']"],
            },
            # 4. the parts that fit a model (Parts button on the model)
            {
                "url": f"id={self.m7120.id}&model=vehicle.model&view_type=form",
                "name": "04_piese_model.png",
                "wait": ".o_form_view",
                "click_btn": "button[name='action_view_products']",
                "wait_after": ".o_kanban_view, .o_list_view",
                "settle": 2500,
            },
            # 5. all fitments: source and Verified flag
            {
                "url": f"action={self.act_fitment}&view_type=list",
                "name": "05_lista_compatibilitati.png",
                "wait": ".o_list_view",
                "settle": 2000,
            },
        ]
        # the Product Catalog block of the Sales settings belongs to the sale_management app
        if self.env["ir.module.module"]._get("sale_management").state == "installed":
            shots.append(
                # 6. the Romanian term of the interface, in the Sales settings
                {
                    "url": f"action={self.act_settings}",
                    "name": "06_setare_termen.png",
                    "wait": "#vehicle_ro_term_setting",
                    "timeout": 40000,
                    "settle": 2000,
                    "eval": "document.querySelector('#vehicle_ro_term_setting').scrollIntoView({block: 'center'})",
                    "highlight": ["#vehicle_ro_term_setting"],
                }
            )
        return shots

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), hide_systray=True)

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US", hide_systray=True)
