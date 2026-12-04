# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from unittest.mock import patch

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSaleXls(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.partner = cls.env["res.partner"].create({"name": "XLS Test Partner"})
        cls.product_a = cls.env["product.product"].create(
            {"name": "XLS Product A", "default_code": "XLSA", "type": "consu", "list_price": 10.0}
        )
        cls.product_b = cls.env["product.product"].create(
            {"name": "XLS Product B", "default_code": "XLSB", "type": "consu", "list_price": 20.0}
        )
        cls.product_c = cls.env["product.product"].create(
            {"name": "XLS Product C", "type": "consu", "list_price": 30.0}
        )

    def _create_order(self, products=None):
        lines = [(0, 0, {"product_id": p.id, "product_uom_qty": 1.0, "price_unit": 5.0}) for p in products or []]
        return self.env["sale.order"].create({"partner_id": self.partner.id, "order_line": lines})

    def test_show_order_lines(self):
        order = self._create_order([self.product_a])
        action = order.show_order_lines()
        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "sale.order.line")
        self.assertEqual(action["domain"], [("order_id", "=", order.id)])
        self.assertEqual(action["context"]["default_order_id"], order.id)
        view = self.env.ref("deltatech_sale_xls.sale_order_line_tree")
        self.assertEqual(action["views"], [(view.id, "list")])

    def test_load_update_existing_lines(self):
        """Lines matching products of the order are updated, the others are dropped."""
        order = self._create_order([self.product_a, self.product_c])
        line_a = order.order_line.filtered(lambda line: line.product_id == self.product_a)
        line_c = order.order_line.filtered(lambda line: line.product_id == self.product_c)
        fields = ["product_id", "product_uom_qty"]
        data = [
            ["[XLSA] XLS Product A", "7"],  # matched by code
            ["XLS Product C", "4"],  # matched by name
            ["[XLSB] XLS Product B", "3"],  # product exists but not on order
            ["[NOPE] Unknown product", "2"],  # product does not exist
        ]
        result = self.env["sale.order.line"].with_context(default_order_id=order.id).load(fields, data)
        self.assertFalse([m for m in result["messages"] if m["type"] == "error"], result["messages"])
        self.assertEqual(len(data), 2)
        self.assertIn(".id", fields)
        self.assertEqual(line_a.product_uom_qty, 7.0)
        self.assertEqual(line_c.product_uom_qty, 4.0)
        self.assertEqual(len(order.order_line), 2)
        self.assertNotIn(self.product_b, order.order_line.product_id)

    def test_load_existing_lines_without_product_column(self):
        order = self._create_order([self.product_a])
        line = order.order_line
        fields = ["product_uom_qty"]
        data = [["9"]]
        # without a product column the ".id" stays empty and no order_id is added, so the standard
        # load would try to create an orphan line; only the preprocessing is checked here
        with patch("odoo.models.BaseModel.load", autospec=True) as mock_load:
            mock_load.return_value = {"ids": [], "messages": []}
            self.env["sale.order.line"].with_context(active_id=order.id).load(fields, data)
        mock_load.assert_called_once()
        self.assertEqual(fields, ["product_uom_qty", ".id"])
        self.assertEqual(data, [["9", ""]])
        self.assertEqual(order.order_line, line)

    def test_load_new_lines_in_empty_order(self):
        order = self._create_order()
        fields = ["product_id", "product_uom_qty", "price_unit"]
        data = [["[XLSA] XLS Product A", "2", "11"], ["XLS Product B", "3", "12"]]
        with patch.object(
            type(self.env["sale.order.line"]), "use_specific_price_formula", autospec=True
        ) as mock_formula:
            result = self.env["sale.order.line"].with_context(default_order_id=order.id).load(fields, data)
        mock_formula.assert_called_once()
        self.assertFalse([m for m in result["messages"] if m["type"] == "error"], result["messages"])
        self.assertIn("order_id", fields)
        self.assertEqual(len(order.order_line), 2)
        self.assertEqual(order.order_line.product_id, self.product_a | self.product_b)
        line_b = order.order_line.filtered(lambda line: line.product_id == self.product_b)
        self.assertEqual(line_b.product_uom_qty, 3.0)
        self.assertEqual(line_b.price_unit, 12.0)

    def test_load_new_lines_without_price(self):
        order = self._create_order()
        fields = ["product_id", "product_uom_qty"]
        data = [["XLS Product C", "5"]]
        result = self.env["sale.order.line"].with_context(default_order_id=order.id).load(fields, data)
        self.assertFalse([m for m in result["messages"] if m["type"] == "error"], result["messages"])
        self.assertEqual(order.order_line.product_id, self.product_c)
        self.assertEqual(order.order_line.product_uom_qty, 5.0)

    def test_use_specific_price_formula_default(self):
        data = [["x", "1"]]
        self.assertIsNone(self.env["sale.order.line"].use_specific_price_formula(data, 1))
        self.assertEqual(data, [["x", "1"]])

    def test_load_order_from_order_id_column(self):
        """Without context the order is taken from the order_id column (database id)."""
        order = self._create_order([self.product_a])
        line = order.order_line
        fields = ["order_id", "product_id", "product_uom_qty"]
        data = [[order.id, "[XLSA] XLS Product A", "6"]]
        with patch("odoo.models.BaseModel.load", autospec=True) as mock_load:
            mock_load.return_value = {"ids": [], "messages": []}
            self.env["sale.order.line"].load(fields, data)
        mock_load.assert_called_once()
        self.assertEqual(fields, ["order_id", "product_id", "product_uom_qty", ".id"])
        self.assertEqual(data[0][-1], str(line.id))

    def test_load_without_order(self):
        """Without any order the import falls through to the standard load, unchanged."""
        fields = ["product_id", "product_uom_qty"]
        data = [["XLS Product A", "1"]]
        with patch("odoo.models.BaseModel.load", autospec=True) as mock_load:
            mock_load.return_value = {"ids": [], "messages": []}
            self.env["sale.order.line"].load(fields, data)
        mock_load.assert_called_once()
        self.assertEqual(fields, ["product_id", "product_uom_qty"])
        self.assertEqual(data, [["XLS Product A", "1"]])

    def _import(self, order, fields, data):
        return self.env["sale.order.line"].with_context(default_order_id=order.id).load(fields, data)

    def _errors(self, result):
        return [m for m in result["messages"] if m["type"] == "error"]

    def test_load_same_product_on_two_lines_is_ambiguous(self):
        """Issue #3510: a product on two lines, without ID or description, is an import error."""
        order = self._create_order([self.product_a, self.product_a])
        fields = ["product_id", "product_uom_qty"]
        data = [["[XLSA] XLS Product A", "7"]]
        result = self._import(order, fields, data)
        errors = self._errors(result)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["rows"], {"from": 0, "to": 0})
        self.assertFalse(result["ids"])
        # base_import reads the same keys as from the standard load
        self.assertEqual(result["nextrow"], 0)
        self.assertEqual(errors[0]["field"], "product_id")
        self.assertEqual(order.order_line.mapped("product_uom_qty"), [1.0, 1.0])

    def test_load_same_product_matched_by_description(self):
        order = self._create_order([self.product_a, self.product_a])
        line_1, line_2 = order.order_line
        line_1.name = "Product A - red"
        line_2.name = "Product A - blue"
        fields = ["product_id", "name", "product_uom_qty"]
        data = [["[XLSA] XLS Product A", "Product A - blue", "8"], ["[XLSA] XLS Product A", "Product A - red", "3"]]
        result = self._import(order, fields, data)
        self.assertFalse(self._errors(result), result["messages"])
        self.assertEqual(line_1.product_uom_qty, 3.0)
        self.assertEqual(line_2.product_uom_qty, 8.0)

    def test_load_same_product_last_free_line(self):
        """A row with an explicit id takes its line; the other row gets the only line left."""
        order = self._create_order([self.product_a, self.product_a])
        line_1, line_2 = order.order_line
        fields = ["product_id", "product_uom_qty", ".id"]
        data = [["[XLSA] XLS Product A", "4", ""], ["[XLSA] XLS Product A", "6", str(line_1.id)]]
        result = self._import(order, fields, data)
        self.assertFalse(self._errors(result), result["messages"])
        self.assertEqual(fields.count(".id"), 1)
        self.assertEqual(line_1.product_uom_qty, 6.0)
        self.assertEqual(line_2.product_uom_qty, 4.0)

    def test_load_explicit_ids_are_kept(self):
        order = self._create_order([self.product_a, self.product_a])
        line_1, line_2 = order.order_line
        fields = ["product_id", "product_uom_qty", ".id"]
        data = [["[XLSA] XLS Product A", "5", str(line_2.id)], ["[XLSA] XLS Product A", "9", str(line_1.id)]]
        result = self._import(order, fields, data)
        self.assertFalse(self._errors(result), result["messages"])
        self.assertEqual(fields, ["product_id", "product_uom_qty", ".id"])
        self.assertEqual(line_1.product_uom_qty, 9.0)
        self.assertEqual(line_2.product_uom_qty, 5.0)

    def test_load_external_id_takes_its_line(self):
        """The line named by an external id is not reused by a row without ID of the same product."""
        order = self._create_order([self.product_a, self.product_a])
        line_1, line_2 = order.order_line
        xid = line_1.export_data(["id"])["datas"][0][0]
        fields = ["id", "product_id", "product_uom_qty"]
        data = [["", "[XLSA] XLS Product A", "4"], [xid, "[XLSA] XLS Product A", "6"]]
        result = self._import(order, fields, data)
        self.assertFalse(self._errors(result), result["messages"])
        self.assertEqual(line_1.product_uom_qty, 6.0)
        self.assertEqual(line_2.product_uom_qty, 4.0)

    def test_load_same_line_on_two_rows(self):
        """Two rows with the same external id are an error, not a silent overwrite."""
        order = self._create_order([self.product_a])
        line = order.order_line
        xid = line.export_data(["id"])["datas"][0][0]
        fields = ["id", "product_id", "product_uom_qty"]
        data = [[xid, "[XLSA] XLS Product A", "4"], [xid, "[XLSA] XLS Product A", "6"]]
        result = self._import(order, fields, data)
        errors = self._errors(result)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["rows"], {"from": 1, "to": 1})
        self.assertEqual(line.product_uom_qty, 1.0)

    def test_load_id_not_on_order(self):
        """An ID of a deleted line or of another order's line is an error, not a new or foreign line."""
        order = self._create_order([self.product_a, self.product_a])
        other = self._create_order([self.product_a])
        deleted = order.order_line[1]
        deleted_xid = deleted.export_data(["id"])["datas"][0][0]
        deleted.unlink()
        for xid in (deleted_xid, other.order_line.export_data(["id"])["datas"][0][0]):
            fields = ["id", "product_id", "product_uom_qty"]
            data = [[xid, "[XLSA] XLS Product A", "8"]]
            result = self._import(order, fields, data)
            self.assertEqual(len(self._errors(result)), 1, xid)
        # the same check without a product column
        fields = [".id", "product_uom_qty"]
        result = self._import(order, fields, [[str(other.order_line.id), "8"]])
        self.assertEqual(len(self._errors(result)), 1)
        self.assertEqual(len(order.order_line), 1)
        self.assertEqual(order.order_line.product_uom_qty, 1.0)
        self.assertEqual(other.order_line.product_uom_qty, 1.0)

    def test_load_order_from_reference_text(self):
        """From the import screen the order_id cell is text: the database id or the order reference."""
        order = self._create_order([self.product_a])
        line = order.order_line
        for value in (str(order.id), order.name):
            fields = ["order_id", "product_id", "product_uom_qty"]
            data = [[value, "[XLSA] XLS Product A", "6"]]
            with patch("odoo.models.BaseModel.load", autospec=True) as mock_load:
                mock_load.return_value = {"ids": [], "messages": []}
                self.env["sale.order.line"].load(fields, data)
            self.assertEqual(data[0][-1], str(line.id), value)

    def test_load_external_id_is_kept(self):
        order = self._create_order([self.product_a, self.product_a])
        line_1 = order.order_line[0]
        xid = line_1.export_data(["id"])["datas"][0][0]
        fields = ["id", "product_id", "product_uom_qty"]
        data = [[xid, "[XLSA] XLS Product A", "12"]]
        result = self._import(order, fields, data)
        self.assertFalse(self._errors(result), result["messages"])
        self.assertEqual(line_1.product_uom_qty, 12.0)
        self.assertEqual(order.order_line[1].product_uom_qty, 1.0)

    def test_load_more_rows_than_lines(self):
        order = self._create_order([self.product_a])
        fields = ["product_id", "product_uom_qty"]
        data = [["[XLSA] XLS Product A", "2"], ["[XLSA] XLS Product A", "3"]]
        result = self._import(order, fields, data)
        errors = self._errors(result)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["rows"], {"from": 1, "to": 1})
        self.assertEqual(order.order_line.product_uom_qty, 1.0)

    def test_load_error_row_after_skipped_rows(self):
        """Rows dropped before an ambiguous row do not shift the row reported by the error."""
        order = self._create_order([self.product_a, self.product_a])
        fields = ["product_id", "product_uom_qty"]
        data = [["[XLSB] XLS Product B", "3"], ["[NOPE] Unknown", "2"], ["[XLSA] XLS Product A", "7"]]
        result = self._import(order, fields, data)
        errors = self._errors(result)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["rows"], {"from": 2, "to": 2})
        self.assertEqual(errors[0]["record"], 2)

    def test_parse_import_data(self):
        """The override only delegates to super; BaseModel has no such method (base_import defines it
        on base_import.import), so calling it on sale.order.line raises AttributeError."""
        with self.assertRaises(AttributeError):
            self.env["sale.order.line"]._parse_import_data([["2"]], ["product_uom_qty"], {})

    def test_load_duplicate_product_and_skipped_rows_reported(self):
        """Two lines with the same product get one row each; skipped rows come back as warnings (#3937)."""
        order = self._create_order([self.product_a, self.product_a])
        first, second = order.order_line
        first.name = "Product A - red"
        second.name = "Product A - blue"
        fields = ["product_id", "name", "product_uom_qty"]
        data = [
            ["[XLSA] XLS Product A", "Product A - red", "9"],
            ["[XLSA] XLS Product A", "Product A - blue", "4"],
            ["[XLSB] XLS Product B", "", "3"],
            ["[NOPE] Unknown", "", "2"],
        ]
        result = self.env["sale.order.line"].with_context(default_order_id=order.id).load(fields, data)
        self.assertFalse([m for m in result["messages"] if m["type"] == "error"], result["messages"])
        self.assertEqual(first.product_uom_qty, 9.0)
        self.assertEqual(second.product_uom_qty, 4.0)
        warnings = [m["message"] for m in result["messages"] if m["type"] == "warning"]
        self.assertEqual(len(warnings), 2, result["messages"])
        self.assertTrue(any("XLSB" in w for w in warnings))
        self.assertTrue(any("NOPE" in w for w in warnings))

    def test_import_order_by_name(self):
        order = self._create_order([self.product_a])
        self.assertEqual(self.env["sale.order.line"]._get_import_order(order.name), order)
        self.assertEqual(self.env["sale.order.line"]._get_import_order(str(order.id)), order)
        self.assertFalse(self.env["sale.order.line"]._get_import_order("NU-EXISTA"))
