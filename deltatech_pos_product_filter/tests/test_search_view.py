from lxml import etree

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPosOrderSearchView(TransactionCase):
    def test_single_product_option_after_customer(self):
        arch = self.env["pos.order"].get_views([(False, "search")])["views"]["search"]["arch"]
        fields = [node.get("name") for node in etree.fromstring(arch).iter("field")]
        self.assertEqual(fields.count("lines"), 1, "The Product option must not be duplicated")
        self.assertEqual(fields[fields.index("partner_id") + 1], "lines")
