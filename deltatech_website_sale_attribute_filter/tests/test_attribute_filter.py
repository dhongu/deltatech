from lxml import html

from odoo import Command
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestAttributeFilter(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].search([], limit=1)
        # only the products of this test are visible in the shop
        cls.env["product.template"].search([("is_published", "=", True)]).is_published = False

        cls.attr_color = cls.env["product.attribute"].create(
            {
                "name": "Color",
                "display_type": "radio",
                "value_ids": [Command.create({"name": n}) for n in ("Red", "Blue", "Black", "Green")],
            }
        )
        cls.attr_size = cls.env["product.attribute"].create(
            {
                "name": "Size",
                "display_type": "radio",
                "value_ids": [Command.create({"name": n}) for n in ("S", "M", "L", "XXL")],
            }
        )
        cls.red, cls.blue, cls.black, cls.green = cls.attr_color.value_ids
        cls.small, cls.medium, cls.large, cls.xxl = cls.attr_size.value_ids
        cls._product("Red Small", cls.red, cls.small)
        cls._product("Blue Medium", cls.blue, cls.medium)
        cls._product("Black Large", cls.black, cls.large)

    @classmethod
    def _product(cls, name, color, size):
        return cls.env["product.template"].create(
            {
                "name": name,
                "type": "consu",
                "list_price": 10.0,
                "sale_ok": True,
                "is_published": True,
                "website_id": cls.website.id,
                "attribute_line_ids": [
                    Command.create({"attribute_id": cls.attr_color.id, "value_ids": [Command.set(color.ids)]}),
                    Command.create({"attribute_id": cls.attr_size.id, "value_ids": [Command.set(size.ids)]}),
                ],
            }
        )

    def _slug(self, record):
        return self.env["ir.http"]._slug(record)

    def _filter_values(self, **selection):
        """Attribute values listed in the desktop filter sidebar, per attribute."""
        params = {self._slug(attr): ",".join(self._slug(v) for v in pavs) for attr, pavs in selection.values()}
        response = self.url_open("/shop", params=params)
        self.assertEqual(response.status_code, 200)
        tree = html.fromstring(response.content)
        found = {self.attr_color: set(), self.attr_size: set()}
        for value in tree.xpath(
            "//div[@id='wsale_products_attributes_collapse']//input[@name='attribute_value']/@value"
        ):
            attr_slug, _sep, value_slug = value.partition("/")
            attr_id = self.env["ir.http"]._unslug(attr_slug)[1]
            value_id = self.env["ir.http"]._unslug(value_slug)[1]
            attribute = self.env["product.attribute"].browse(attr_id)
            found.setdefault(attribute, set()).add(value_id)
        return found

    def test_no_selection_hides_unused_values(self):
        found = self._filter_values()
        self.assertEqual(found[self.attr_color], set((self.red | self.blue | self.black).ids))
        self.assertEqual(found[self.attr_size], set((self.small | self.medium | self.large).ids))

    def test_selection_narrows_other_attributes(self):
        found = self._filter_values(color=(self.attr_color, self.red))
        # other attributes: only the values of the products found
        self.assertEqual(found[self.attr_size], set(self.small.ids))
        # the filtered attribute keeps its other values (dhongu/deltatech#4536)
        self.assertEqual(found[self.attr_color], set((self.red | self.blue | self.black).ids))

    def test_two_attributes_selected(self):
        found = self._filter_values(
            color=(self.attr_color, self.red),
            size=(self.attr_size, self.medium),
        )
        # Color ignores its own selection, keeps Size = M (blue) and the selected red
        self.assertEqual(found[self.attr_color], set((self.red | self.blue).ids))
        # Size ignores its own selection, keeps Color = red (S) and the selected M
        self.assertEqual(found[self.attr_size], set((self.small | self.medium).ids))

    def test_two_values_of_same_attribute(self):
        found = self._filter_values(color=(self.attr_color, self.red | self.blue))
        self.assertEqual(found[self.attr_color], set((self.red | self.blue | self.black).ids))
        self.assertEqual(found[self.attr_size], set((self.small | self.medium).ids))
