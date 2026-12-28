# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import timedelta
from unittest.mock import patch

from freezegun import freeze_time

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged

from odoo.addons.product.models.product_pricelist import ProductPricelist


@tagged("post_install", "-at_install")
class TestLabelQueue(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["product.label.shop"].search([]).unlink()
        cls.env["product.label.change"].search([]).unlink()
        cls.Change = cls.env["product.label.change"]
        cls.Queue = cls.env["product.label.queue"]
        cls.company = cls.env.company
        cls.categ = cls.env["product.category"].create({"name": "Shelf"})
        cls.tax = cls.env["account.tax"].create(
            {
                "name": "VAT 21%",
                "amount": 21,
                "type_tax_use": "sale",
                "price_include_override": "tax_excluded",
                "company_id": cls.company.id,
            }
        )
        cls.product = cls._create_product("Mug", 100)
        cls.other = cls._create_product("Flask", 50)
        cls.pricelist = cls.env["product.pricelist"].create({"name": "Store", "company_id": cls.company.id})
        cls.shop = cls.env["product.label.shop"].create(
            {"name": "Downtown", "categ_ids": [Command.set(cls.categ.ids)], "pricelist_id": cls.pricelist.id}
        )

    @classmethod
    def _create_product(cls, name, price, **vals):
        return cls.env["product.product"].create(
            {
                "name": name,
                "list_price": price,
                "categ_id": cls.categ.id,
                "taxes_id": [Command.set(cls.tax.ids)],
                **vals,
            }
        )

    def _process(self):
        remaining = 1
        while remaining:
            remaining = self.Change._process_batch()[1]

    def _start(self, shop=None):
        (shop or self.shop).action_start()
        self._process()

    def _line(self, product=None, shop=None):
        return self.Queue.search(
            [("shop_id", "=", (shop or self.shop).id), ("product_id", "=", (product or self.product).id)]
        )

    def _rule(self, product=None, price=80, **vals):
        return self.env["product.pricelist.item"].create(
            {
                "pricelist_id": self.pricelist.id,
                "applied_on": "1_product",
                "product_tmpl_id": (product or self.product).product_tmpl_id.id,
                "compute_price": "fixed",
                "fixed_price": price,
                **vals,
            }
        )

    # ---------------------------------------------------------------------------------------------
    # Off by default
    # ---------------------------------------------------------------------------------------------

    def test_nothing_recorded_without_running_store(self):
        self.product.list_price = 110
        self.product.barcode = "TESTOFF"
        self._rule()
        self._create_product("New", 10)
        self.tax.amount = 19
        self.assertFalse(self.Change.search([]))
        self.assertEqual(self.Change._process_batch(), (0, 0))
        self.assertFalse(self.Queue.search([]))

    def test_stop(self):
        self._start()
        self.product.list_price = 110
        self.shop.action_stop()
        self.assertFalse(self.env["product.label.shop"]._is_queue_enabled())
        self.product.list_price = 120
        self._process()
        self.assertFalse(self.Change.search([]))

    # ---------------------------------------------------------------------------------------------
    # Start
    # ---------------------------------------------------------------------------------------------

    def test_start_labels_are_correct(self):
        self.shop.action_start()
        self.assertTrue(self.shop.pending_count)
        self._process()
        self.shop.invalidate_recordset()
        self.assertFalse(self.shop.pending_count)
        lines = self.Queue.search([("shop_id", "=", self.shop.id)])
        self.assertEqual(lines.product_id, self.product | self.other)
        self.assertEqual(set(lines.mapped("state")), {"printed"})
        self.assertAlmostEqual(self._line().printed_price, 121)

    def test_start_print_all(self):
        self.shop.action_start_print_all()
        self._process()
        self.assertEqual(self.shop.to_print_count, 2)
        self.assertEqual(self._line().reason, "Not printed yet")

    def test_start_again(self):
        self._start()
        self.shop.action_stop()
        self.shop.action_start_print_all()
        self._process()
        self.assertEqual(self.shop.to_print_count, 2)
        self.shop.action_stop()
        self.product.list_price = 110
        self._start()
        self.assertEqual(self.shop.to_print_count, 0)
        self.assertAlmostEqual(self._line().printed_price, 133.1)

    # ---------------------------------------------------------------------------------------------
    # Detection
    # ---------------------------------------------------------------------------------------------

    def test_list_price_and_return(self):
        self._start()
        self.product.list_price = 110
        self._process()
        line = self._line()
        self.assertEqual(line.state, "to_print")
        self.assertEqual(line.reason, "Price")
        self.assertAlmostEqual(line.printed_price, 121)
        self.assertAlmostEqual(line.price, 133.1)
        self.assertEqual(self._line(self.other).state, "printed")
        # the printed price is back: the line closes by itself
        self.product.list_price = 100
        self._process()
        self.assertEqual(line.state, "printed")

    def test_change_by_product_manager(self):
        """The user who changes the price has no rights on the queue"""
        user = new_test_user(self.env, "label_manager", groups="base.group_user,product.group_product_manager")
        self._start()
        self.product.with_user(user).list_price = 110
        self._rule(product=self.other, price=40).with_user(user).fixed_price = 45
        self._process()
        self.assertEqual(self._line().state, "to_print")
        self.assertAlmostEqual(self._line(self.other).price, 54.45)

    def test_split_in_several_steps(self):
        """The changes over the limit of one split are not forgotten"""
        self._start()
        self.Change.create([{"template_ids": self.product.product_tmpl_id.ids} for _i in range(5001)])
        self.assertTrue(self.Change._process_batch()[1])

    def test_name_barcode_reference(self):
        self._start()
        self.product.write({"name": "Big mug", "barcode": "TEST0001", "default_code": "MUG"})
        self._process()
        line = self._line()
        self.assertEqual(line.state, "to_print")
        self.assertTrue(line.name_changed and line.barcode_changed)
        self.assertFalse(line.price_changed)
        self.assertEqual((line.label_name, line.label_barcode, line.label_code), ("Big mug", "TEST0001", "MUG"))

    def test_name_in_store_language(self):
        self.env["res.lang"]._activate_lang("ro_RO")
        self.shop.lang = "ro_RO"
        self.product.with_context(lang="ro_RO").name = "Cană"
        self._start()
        self.assertEqual(self._line().label_name, "Cană")
        self.product.with_context(lang="en_US").name = "Big mug"
        self._process()
        self.assertEqual(self._line().state, "printed")

    def test_taxes(self):
        self._start()
        self.tax.amount = 11
        self._process()
        self.assertEqual(self._line().state, "to_print")
        self.assertAlmostEqual(self._line().price, 111)
        self.assertEqual(self._line(self.other).state, "to_print")
        self.tax.amount = 21
        self._process()
        self.assertEqual(self._line().state, "printed")
        self.product.taxes_id = False
        self._process()
        self.assertAlmostEqual(self._line().price, 100)
        self.assertEqual(self._line(self.other).state, "printed")

    def test_unit_price(self):
        self._start()
        self.product.product_tmpl_id.write(
            {
                "label_net_content": 500,
                "label_net_content_uom_id": self.env.ref("uom.product_uom_gram").id,
                "label_unit_price_uom_id": self.env.ref("uom.product_uom_kgm").id,
            }
        )
        self._process()
        self.assertEqual(self._line().state, "to_print")
        self.assertAlmostEqual(self._line().unit_price, 242)

    def test_pricelist_rule(self):
        self._start()
        rule = self._rule(price=80)
        self._process()
        self.assertAlmostEqual(self._line().price, 96.8)
        self.assertEqual(self._line(self.other).state, "printed")
        # the rule moves to another product: both labels change
        rule.product_tmpl_id = self.other.product_tmpl_id
        self._process()
        self.assertEqual(self._line().state, "printed")
        self.assertAlmostEqual(self._line(self.other).price, 96.8)
        rule.unlink()
        self._process()
        self.assertEqual(self._line(self.other).state, "printed")

    def test_category_and_global_rule(self):
        self._start()
        rule = self.env["product.pricelist.item"].create(
            {
                "pricelist_id": self.pricelist.id,
                "applied_on": "2_product_category",
                "categ_id": self.categ.id,
                "compute_price": "discount",
                "price_discount": 10,
            }
        )
        self._process()
        self.assertAlmostEqual(self._line().price, 108.9)
        rule.write({"applied_on": "3_global", "price_discount": 50})
        self._process()
        self.assertAlmostEqual(self._line().price, 60.5)

    def test_base_pricelist(self):
        base = self.env["product.pricelist"].create({"name": "Base", "company_id": self.company.id})
        self.env["product.pricelist.item"].create(
            {
                "pricelist_id": self.pricelist.id,
                "applied_on": "3_global",
                "compute_price": "discount",
                "base": "pricelist",
                "base_pricelist_id": base.id,
            }
        )
        unrelated = self.env["product.pricelist"].create({"name": "Other", "company_id": self.company.id})
        self._start()
        self._rule(pricelist_id=unrelated.id, price=1)
        self._process()
        self.assertEqual(self._line().state, "printed")
        self._rule(pricelist_id=base.id, price=70)
        self._process()
        self.assertAlmostEqual(self._line().price, 84.7)

    def test_dated_rule(self):
        """The price at the cash register changes at the start and at the end, without any write"""
        now = fields.Datetime.now()
        start, end = now + timedelta(days=1), now + timedelta(days=3)
        self._start()
        self._rule(price=80, date_start=start, date_end=end)
        self._process()
        self.assertEqual(self._line().state, "printed")
        cron = self.env.ref("deltatech_price_change_label.ir_cron_label_queue")
        calls = self.env["ir.cron.trigger"].search([("cron_id", "=", cron.id)]).mapped("call_at")
        self.assertIn(start, calls)
        self.assertIn(end + timedelta(seconds=1), calls)

        with freeze_time(start - timedelta(seconds=1)):
            self._process()
            self.assertEqual(self._line().state, "printed")
        with freeze_time(start):
            self._process()
            self.assertEqual(self._line().state, "to_print")
            self.assertAlmostEqual(self._line().price, 96.8)
            self.shop._mark_printed(self.product)
            self.assertEqual(self._line().state, "printed")
        with freeze_time(end):
            self._process()
            self.assertEqual(self._line().state, "printed")
        with freeze_time(end + timedelta(seconds=1)):
            self._process()
            self.assertEqual(self._line().state, "to_print")
            self.assertAlmostEqual(self._line().price, 121)

    def test_dated_rule_after_a_missed_run(self):
        """The scheduled action was stopped: a promotion started and ended meanwhile"""
        now = fields.Datetime.now()
        self._start()
        self._rule(price=80, date_start=now + timedelta(days=1), date_end=now + timedelta(days=9))
        self._process()
        with freeze_time(now + timedelta(days=5)):
            self._process()
            self.assertEqual(self._line().state, "to_print")

    def test_daily_check(self):
        """The cost is not announced by a write on the label fields"""
        self.env["product.pricelist.item"].create(
            {
                "pricelist_id": self.pricelist.id,
                "applied_on": "3_global",
                "compute_price": "discount",
                "base": "standard_price",
            }
        )
        self._start()
        self.product.standard_price = 60
        self._process()
        self.assertEqual(self._line().state, "printed")
        self.Change._cron_full_check()
        self._process()
        self.assertEqual(self._line().state, "to_print")
        self.assertAlmostEqual(self._line().price, 72.6)

    # ---------------------------------------------------------------------------------------------
    # Products of the store
    # ---------------------------------------------------------------------------------------------

    def test_new_and_archived_product(self):
        self._start()
        product = self._create_product("Plate", 20)
        outside = self._create_product("Service", 20, type="service")
        self._process()
        self.assertEqual(self._line(product).state, "to_print")
        self.assertFalse(self._line(outside))
        product.active = False
        self._process()
        self.assertFalse(self._line(product))

    def test_store_locations(self):
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.company.id)], limit=1)
        shelf = self.env["stock.location"].create({"name": "Shelf 1", "location_id": warehouse.lot_stock_id.id})
        self.shop.location_ids = shelf
        self.product.is_storable = True
        self.other.is_storable = True
        Quant = self.env["stock.quant"]
        Quant._update_available_quantity(self.product, shelf, 5)
        self._start()
        self.assertEqual(self._line().location_id, shelf)
        self.assertFalse(self._line(self.other))
        # out of stock: the label stays on the shelf and is still followed
        Quant._update_available_quantity(self.product, shelf, -5)
        self.product.list_price = 110
        self._process()
        self.assertEqual(self._line().state, "to_print")
        self.assertEqual(self._line().location_id, shelf)

    def test_store_and_company(self):
        """Each store has its price list; the store of another company has its taxes and its rights"""
        company = self.env["res.company"].create({"name": "Second company"})
        tax = self.env["account.tax"].with_company(company).search(
            [("company_id", "=", company.id), ("type_tax_use", "=", "sale")], limit=1
        ) or self.env["account.tax"].with_company(company).create(
            {
                "name": "VAT 10%",
                "amount": 10,
                "type_tax_use": "sale",
                "price_include_override": "tax_excluded",
                "company_id": company.id,
                "country_id": self.tax.country_id.id,
                "tax_group_id": self.env["account.tax.group"]
                .create({"name": "VAT", "company_id": company.id, "country_id": self.tax.country_id.id})
                .id,
            }
        )
        self.product.sudo().taxes_id = [Command.link(tax.id)]
        second = self.env["product.label.shop"].create(
            {"name": "Second", "company_id": company.id, "categ_ids": [Command.set(self.categ.ids)]}
        )
        outlet = self.env["product.label.shop"].create({"name": "Outlet", "categ_ids": [Command.set(self.categ.ids)]})
        self._start(self.shop | second | outlet)
        self.assertAlmostEqual(self._line().price, 121)
        self.assertAlmostEqual(self._line(shop=second).price, 100 * (1 + tax.amount / 100))
        self._rule(price=80)
        self._process()
        self.assertEqual(self._line().state, "to_print")
        self.assertEqual(self._line(shop=outlet).state, "printed")
        self.assertEqual(self._line(shop=second).state, "printed")

        user = new_test_user(self.env, "label_user", groups="sales_team.group_sale_salesman")
        lines = self.Queue.with_user(user).search([])
        self.assertEqual(lines.shop_id, self.shop | outlet)
        with self.assertRaises(AccessError):
            self._line(shop=second).with_user(user).action_mark_printed()

    def test_company_check(self):
        """A line links only products and locations of the company of the store, or shared ones"""
        company = self.env["res.company"].create({"name": "Second company"})
        own = self._create_product("Own", 10, company_id=self.company.id)
        foreign = self._create_product("Foreign", 10, company_id=company.id)
        Location = self.env["stock.location"]
        shared = Location.create({"name": "Shared", "usage": "internal", "company_id": False})
        shelf, foreign_shelf = Location.create(
            [
                {"name": name, "location_id": shared.id, "company_id": owner.id}
                for name, owner in (("Shelf", self.company), ("Foreign shelf", company))
            ]
        )
        self.assertFalse(self.product.company_id)
        with self.assertRaises(UserError):
            self.Queue.create({"shop_id": self.shop.id, "product_id": foreign.id})
        with self.assertRaises(UserError):
            self.Queue.create({"shop_id": self.shop.id, "product_id": self.product.id, "location_id": foreign_shelf.id})

        # the stock of the other company, under the shared location, does not stop the check
        products = self.product | self.other | own
        products.is_storable = True
        Quant = self.env["stock.quant"]
        Quant._update_available_quantity(self.product, shelf, 1)
        Quant._update_available_quantity(self.product, foreign_shelf, 100)
        Quant._update_available_quantity(self.other, foreign_shelf, 100)
        Quant._update_available_quantity(own, shared, 1)
        self.shop.location_ids = shared
        self._start()
        self.assertEqual(self._line().location_id, shelf)
        self.assertEqual(self._line(own).location_id, shared)
        self.assertFalse(self._line(self.other))
        self.assertFalse(self._line(foreign))

        # the store moves to the other company: the lines of the old company leave the queue
        self.shop.write({"company_id": company.id, "pricelist_id": False, "location_ids": [Command.clear()]})
        self._process()
        self.assertFalse(self._line(own))
        self.assertTrue(self._line(foreign))
        self.assertEqual(self._line().company_id, company)

    # ---------------------------------------------------------------------------------------------
    # Printing
    # ---------------------------------------------------------------------------------------------

    def _wizard(self, lines):
        action = lines.action_print_labels()
        return lines.env["product.product.label"].with_context(**action["context"]).create({})

    def test_print_from_queue(self):
        user = new_test_user(self.env, "label_user", groups="sales_team.group_sale_salesman")
        self._start()
        self._rule(price=80)
        self._rule(product=self.other, price=40)
        self._process()
        lines = (self._line() | self._line(self.other)).with_user(user)
        self.assertEqual(set(lines.mapped("state")), {"to_print"})
        wizard = self._wizard(lines)
        self.assertEqual(wizard.pricelist_id, self.pricelist)
        self.assertEqual(wizard.layout_id, self.shop.layout_id)
        # the printed label and the queue have the same price
        prices = {line.product_id: line.price_incl for line in wizard.label_lines}
        for line in lines:
            self.assertAlmostEqual(prices[line.product_id], line.price)
        wizard.label_lines.filtered(lambda line: line.product_id == self.other).quantity = 0
        wizard.print_labels()
        self.assertEqual(self._line().state, "printed")
        self.assertEqual(self._line().printed_uid, user)
        self.assertAlmostEqual(self._line().printed_price, 96.8)
        self.assertEqual(self._line(self.other).state, "to_print")

    def test_print_one_store(self):
        other_shop = self.shop.copy({"name": "Uptown"})
        self.assertEqual(other_shop.state, "draft")
        self._start(self.shop | other_shop)
        lines = self.Queue.search([("product_id", "=", self.product.id)])
        self.assertEqual(len(lines), 2)
        with self.assertRaises(UserError):
            lines.action_print_labels()

    def test_reprint_and_mark(self):
        self._start()
        line = self._line()
        line.action_reprint()
        self.assertEqual(line.state, "to_print")
        # a check does not close it: the label is really missing
        self.shop.action_check_now()
        self._process()
        self.assertEqual(line.state, "to_print")
        line.action_mark_printed()
        self.assertEqual(line.state, "printed")

    def test_report_in_store_language(self):
        self.env["res.lang"]._activate_lang("ro_RO")
        self.shop.lang = "ro_RO"
        self.product.with_context(lang="ro_RO").name = "Cană de test"
        self._start()
        wizard = self._wizard(self._line())
        html = self.env["ir.actions.report"]._render_qweb_html("deltatech_price_change_label.shelf_label", wizard.ids)[
            0
        ]
        self.assertIn("Cană de test", html.decode())
        self.assertIn("121,00", html.decode())

    # ---------------------------------------------------------------------------------------------
    # Volume
    # ---------------------------------------------------------------------------------------------

    def test_large_volume(self):
        """The save of thousands of products or rules computes no price and leaves one row to check"""
        count = 3000
        templates = self.env["product.template"].create(
            [
                {
                    "name": f"Item {i}",
                    "list_price": 10,
                    "categ_id": self.categ.id,
                    "taxes_id": [Command.set(self.tax.ids)],
                }
                for i in range(count)
            ]
        )
        self._start()
        self.assertEqual(self.Queue.search_count([("shop_id", "=", self.shop.id)]), count + 2)
        self.env.flush_all()

        def forbidden(*args, **kwargs):
            raise AssertionError("price computed while saving")

        with patch.object(ProductPricelist, "_compute_price_rule", forbidden):
            templates.write({"sale_ok": True})
            self.env.flush_all()
            self.assertEqual(self.Change.search_count([]), 1)
            self.env["product.pricelist.item"].create(
                [
                    {
                        "pricelist_id": self.pricelist.id,
                        "applied_on": "1_product",
                        "product_tmpl_id": template.id,
                        "compute_price": "fixed",
                        "fixed_price": 8,
                        "date_end": "2099-12-31 23:59:59",
                    }
                    for template in templates
                ]
            )
            self.env.flush_all()
        self.assertEqual(self.Change.search_count([]), 2)
        cron = self.env.ref("deltatech_price_change_label.ir_cron_label_queue")
        triggers = self.env["ir.cron.trigger"].search([("cron_id", "=", cron.id), ("call_at", ">", "2099-01-01")])
        self.assertEqual(len(triggers), 1)

        # the scheduled action works in small transactions
        checked, remaining = self.Change._process_batch()
        self.assertEqual((checked, remaining), (1, count // self.Change._get_batch_size() - 1))
        self._process()
        self.assertEqual(self.shop.to_print_count, count)

    def test_import_one_by_one(self):
        """A record by record import wakes up the scheduled action only once"""
        self._start()
        cron = self.env.ref("deltatech_price_change_label.ir_cron_label_queue")
        self.env.cr.precommit.data.pop("deltatech_price_change_label.triggers", None)
        domain = [("cron_id", "=", cron.id)]
        before = self.env["ir.cron.trigger"].search_count(domain)
        for price in range(101, 121):
            self.product.list_price = price
        self.assertEqual(self.env["ir.cron.trigger"].search_count(domain), before + 1)
        self._process()
        self.assertAlmostEqual(self._line().price, 145.2)

    def test_cron(self):
        self.shop.action_start()
        with self.enter_registry_test_mode():
            self.env.ref("deltatech_price_change_label.ir_cron_label_queue").method_direct_trigger()
        self.assertEqual(self._line().state, "printed")
