# © 2027 Terrabit
# See README.rst file on addons root folder for license details
from odoo import Command
from odoo.tests import HttpCase, tagged


class ShopFilterCommon(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.website.shop_filter_no_reload = True
        cls.env["product.template"].search([("is_published", "=", True)]).is_published = False
        for name in ("products_attributes", "filter_products_price", "filter_products_tags"):
            cls.env.ref(f"website_sale.{name}").active = True
        color = cls._attribute("TB Colour", ["TB Red", "TB Blue"])
        cls.size = size = cls._attribute("TB Size", ["TB Small", "TB Medium", "TB Large"])
        tag = cls.env["product.tag"].create({"name": "TB Promo"})
        cls._product("TB Red shirt", 50, {color: ["TB Red"], size: ["TB Small", "TB Medium"]})
        blue = cls._product("TB Blue shirt", 100, {color: ["TB Blue"], size: ["TB Medium", "TB Large"]})
        blue.product_tag_ids = tag

    @classmethod
    def _attribute(cls, name, values):
        return cls.env["product.attribute"].create(
            {
                "name": name,
                "display_type": "radio",
                "create_variant": "no_variant",
                "value_ids": [Command.create({"name": value}) for value in values],
            }
        )

    @classmethod
    def _product(cls, name, price, values):
        return cls.env["product.template"].create(
            {
                "name": name,
                "list_price": price,
                "taxes_id": False,
                "is_published": True,
                "website_id": cls.website.id,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": attribute.id,
                            "value_ids": [
                                Command.set(attribute.value_ids.filtered(lambda v, names=names: v.name in names).ids)
                            ],
                        }
                    )
                    for attribute, names in values.items()
                ],
            }
        )


@tagged("post_install", "-at_install")
class TestShopFilterNoReload(ShopFilterCommon):
    def test_selection_and_history(self):
        self.start_tour("/shop", "tb_shop_filter_no_reload")

    def test_quick_selections(self):
        """O selecție făcută înainte de răspunsul celei anterioare nu o pierde pe aceasta."""
        self.start_tour("/shop", "tb_shop_filter_no_reload_quick")

    def test_collapsible_and_dropdown(self):
        self.env.ref("website_sale.products_attributes_collapsible").active = True
        self.size.display_type = "select"
        self.start_tour("/shop", "tb_shop_filter_no_reload_collapsible")

    def test_refused_request_reloads(self):
        self.start_tour("/shop", "tb_shop_filter_no_reload_fallback")

    def test_option_off_reloads(self):
        self.website.shop_filter_no_reload = False
        response = self.url_open("/shop")
        self.assertNotIn("data-shop-filter-no-reload", response.text)
        self.assertNotIn("tb_shop_filter_status", response.text)
        self.start_tour("/shop", "tb_shop_filter_reload")

    def test_settings(self):
        settings = self.env["res.config.settings"].create({"website_id": self.website.id})
        self.assertTrue(settings.shop_filter_no_reload)
        settings.shop_filter_no_reload = False
        self.assertFalse(self.website.shop_filter_no_reload)


@tagged("post_install", "-at_install")
class TestShopFilterNoReloadMobile(ShopFilterCommon):
    browser_size = "375x667"
    touch_enabled = True

    def test_offcanvas_stays_open(self):
        self.start_tour("/shop", "tb_shop_filter_no_reload_mobile")
