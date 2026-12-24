from unittest.mock import MagicMock, patch

from odoo.tests.common import TransactionCase

from odoo.addons.deltatech_website_sale_attribute_filter.controllers.main import WebsiteSaleAttributeFilter
from odoo.addons.website_sale.controllers.main import WebsiteSale


class TestAttributeFilter(TransactionCase):
    def setUp(self):
        super().setUp()
        self.controller = WebsiteSaleAttributeFilter()

        # Create Attributes
        self.attr_color = self.env["product.attribute"].create(
            {
                "name": "Color",
                "display_type": "color",
            }
        )
        self.val_red = self.env["product.attribute.value"].create(
            {
                "name": "Red",
                "attribute_id": self.attr_color.id,
            }
        )
        self.val_blue = self.env["product.attribute.value"].create(
            {
                "name": "Blue",
                "attribute_id": self.attr_color.id,
            }
        )

        self.attr_size = self.env["product.attribute"].create(
            {
                "name": "Size",
                "display_type": "radio",
            }
        )
        self.val_small = self.env["product.attribute.value"].create(
            {
                "name": "Small",
                "attribute_id": self.attr_size.id,
            }
        )
        self.val_large = self.env["product.attribute.value"].create(
            {
                "name": "Large",
                "attribute_id": self.attr_size.id,
            }
        )

        # Create Products
        self.product_red_small = self.env["product.template"].create(
            {
                "name": "Red Small Product",
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": self.attr_color.id,
                            "value_ids": [(6, 0, [self.val_red.id])],
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "attribute_id": self.attr_size.id,
                            "value_ids": [(6, 0, [self.val_small.id])],
                        },
                    ),
                ],
            }
        )

    def test_attribute_filter_logic(self):
        # We need to mock 'request' because the controller uses it
        mock_request = MagicMock()
        mock_request.env = self.env

        with MagicMock() as mock_response:
            mock_response.qcontext = {"search_product": self.product_red_small}

            with (
                patch("odoo.addons.deltatech_website_sale_attribute_filter.controllers.main.request", mock_request),
                patch.object(WebsiteSale, "shop", return_value=mock_response),
            ):
                res = self.controller.shop()

                active_ids = res.qcontext.get("active_attribute_value_ids")

                self.assertIn(self.val_red.id, active_ids)
                self.assertIn(self.val_small.id, active_ids)
                self.assertNotIn(self.val_blue.id, active_ids)
                self.assertNotIn(self.val_large.id, active_ids)

    def test_attribute_filter_empty(self):
        mock_request = MagicMock()
        mock_request.env = self.env

        with MagicMock() as mock_response:
            mock_response.qcontext = {"search_product": self.env["product.template"]}

            with (
                patch("odoo.addons.deltatech_website_sale_attribute_filter.controllers.main.request", mock_request),
                patch.object(WebsiteSale, "shop", return_value=mock_response),
            ):
                res = self.controller.shop()
                active_ids = res.qcontext.get("active_attribute_value_ids")
                self.assertEqual(len(active_ids), 0)

    def _create_blue_large(self):
        return self.env["product.template"].create(
            {
                "name": "Blue Large Product",
                "attribute_line_ids": [
                    (0, 0, {"attribute_id": self.attr_color.id, "value_ids": [(6, 0, [self.val_blue.id])]}),
                    (0, 0, {"attribute_id": self.attr_size.id, "value_ids": [(6, 0, [self.val_large.id])]}),
                ],
            }
        )

    def _run_shop_with_selection(self, attrib_values, all_products):
        """Rulează shop() cu valorile bifate `attrib_values`; căutarea simulată aplică
        filtrul core: SAU în același atribut, ȘI între atribute."""

        def fake_lookup(_self, options, post, search, website):
            products = all_products
            for value_ids in (options.get("attribute_value_dict") or {}).values():
                products = products.filtered(
                    lambda p, ids=value_ids: set(p.attribute_line_ids.value_ids.ids) & set(ids)
                )
            return None, len(products), products

        current = fake_lookup(None, {"attribute_value_dict": attrib_values}, {}, "", None)[2]
        mock_request = MagicMock()
        mock_request.env = self.env
        mock_request.deltatech_attribute_filter_lookup = ({"attribute_value_dict": attrib_values}, {}, "", None)
        mock_response = MagicMock()
        mock_response.qcontext = {"search_product": current, "attrib_values": attrib_values}
        with (
            patch("odoo.addons.deltatech_website_sale_attribute_filter.controllers.main.request", mock_request),
            patch.object(WebsiteSale, "shop", return_value=mock_response),
            patch.object(WebsiteSale, "_shop_lookup_products", fake_lookup),
        ):
            return self.controller.shop().qcontext["active_attribute_value_ids"]

    def test_attribute_filter_keeps_sibling_values(self):
        """#4536: după bifarea Roșu, Albastru rămâne în filtru, ca să poată fi bifat și el."""
        all_products = self.product_red_small | self._create_blue_large()
        active_ids = self._run_shop_with_selection({self.attr_color.id: [self.val_red.id]}, all_products)

        self.assertIn(self.val_red.id, active_ids)
        self.assertIn(self.val_blue.id, active_ids)
        # Mărimea nu e filtrată: urmează rezultatul curent (doar produsul roșu)
        self.assertIn(self.val_small.id, active_ids)
        self.assertNotIn(self.val_large.id, active_ids)

    def test_attribute_filter_other_attribute_restricts(self):
        """Valorile unui atribut bifat țin cont de selecția celorlalte atribute."""
        all_products = self.product_red_small | self._create_blue_large()
        active_ids = self._run_shop_with_selection(
            {self.attr_color.id: [self.val_red.id], self.attr_size.id: [self.val_small.id]}, all_products
        )

        # Culoare, calculată cu Mărime = Small: doar Roșu
        self.assertIn(self.val_red.id, active_ids)
        self.assertNotIn(self.val_blue.id, active_ids)
        # Mărime, calculată cu Culoare = Roșu: doar Small
        self.assertIn(self.val_small.id, active_ids)
        self.assertNotIn(self.val_large.id, active_ids)

    def test_attribute_filter_keeps_selected_values(self):
        """O valoare bifată rămâne în filtru (ca să poată fi debifată) chiar dacă selecția altui
        atribut îi exclude toate produsele: Roșu + Albastru + Large găsește doar produsul albastru
        Large, iar Culoare, calculată cu Mărime = Large, n-ar mai avea Roșu."""
        all_products = self.product_red_small | self._create_blue_large()
        active_ids = self._run_shop_with_selection(
            {self.attr_color.id: [self.val_red.id, self.val_blue.id], self.attr_size.id: [self.val_large.id]},
            all_products,
        )

        self.assertIn(self.val_red.id, active_ids)
        self.assertIn(self.val_blue.id, active_ids)
        self.assertIn(self.val_large.id, active_ids)

    def test_attribute_filter_empty_result_with_selection(self):
        """Roșu + Large nu găsește niciun produs: filtrul fațetat rulează și pe rezultat gol, deci
        valorile bifate rămân (se pot debifa), iar o valoare nefolosită (Verde) nu apare."""
        val_green = self.env["product.attribute.value"].create({"name": "Green", "attribute_id": self.attr_color.id})
        all_products = self.product_red_small | self._create_blue_large()
        active_ids = self._run_shop_with_selection(
            {self.attr_color.id: [self.val_red.id], self.attr_size.id: [self.val_large.id]}, all_products
        )

        self.assertTrue(active_ids)
        self.assertIn(self.val_red.id, active_ids)
        self.assertIn(self.val_large.id, active_ids)
        # Culoare, calculată cu Mărime = Large: Albastru; Mărime, calculată cu Culoare = Roșu: Small
        self.assertIn(self.val_blue.id, active_ids)
        self.assertIn(self.val_small.id, active_ids)
        self.assertNotIn(val_green.id, active_ids)
