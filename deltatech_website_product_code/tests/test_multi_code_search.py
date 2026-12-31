# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestMultiCodeSearchComplete(TransactionCase):
    """#3494: the pasted-code search counts, ranks and paginates the complete set of matches."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.products = cls.env["product.template"].create(
            [{"name": f"WPCMULTI{i:04d}", "type": "consu"} for i in range(520)]
        )
        cls.other = cls.env["product.template"].create(
            [{"name": f"WPCOTHER{i:04d}", "type": "consu", "default_code": f"WPCMULTI{9000 + i}"} for i in range(5)]
        )
        cls.all_ids = cls.products.ids + cls.other.ids

    def _fetch(self, offset, limit, fields=("name",)):
        search_detail = {"base_domain": [[("id", "in", self.all_ids)]], "search_fields": list(fields)}
        return self.env["product.template"]._search_fetch_multi_code(
            search_detail, ["WPCMULTI"], offset, limit, "id desc"
        )

    def test_more_matches_than_the_old_branch_cap(self):
        results, count = self._fetch(0, 20)
        self.assertEqual(count, 520)
        # The highest id ranks first in this order, although it is past the first 500 ids
        self.assertEqual(results[0], self.products[-1])
        self.assertEqual(len(results), 20)

    def test_overlapping_branches_are_counted_once(self):
        # The 520 products match on name, the other 5 on default_code only
        results, count = self._fetch(0, 20, fields=("name", "default_code"))
        self.assertEqual(count, 525)
        self.assertEqual(results[:5], self.other.sorted("id", reverse=True))

    def test_successive_pages_cover_every_match(self):
        seen = self.env["product.template"]
        for offset in range(0, 520, 100):
            results, count = self._fetch(offset, 100)
            self.assertEqual(count, 520, offset)
            seen |= results
        self.assertEqual(seen, self.products)

    def test_last_page_keeps_the_full_count(self):
        results, count = self._fetch(500, 100)
        self.assertEqual(len(results), 20)
        self.assertEqual(count, 520)

    def test_without_limit(self):
        results, count = self._fetch(0, None)
        self.assertEqual(len(results), 520)
        self.assertEqual(count, 520)
