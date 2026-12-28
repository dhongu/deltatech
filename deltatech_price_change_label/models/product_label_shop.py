# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.fields import Domain


class ProductLabelShop(models.Model):
    _name = "product.label.shop"
    _description = "Label Store"
    _check_company_auto = True
    _order = "name, id"

    def _default_layout_id(self):
        return self.env.ref("deltatech_price_change_label.report_shelf_label", raise_if_not_found=False)

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one("res.company", required=True, index=True, default=lambda self: self.env.company)
    state = fields.Selection(
        [("draft", "Stopped"), ("running", "Running")],
        default="draft",
        required=True,
        readonly=True,
        copy=False,
        help="The labels are followed only for the running stores.",
    )
    warehouse_id = fields.Many2one("stock.warehouse", check_company=True)
    location_ids = fields.Many2many(
        "stock.location",
        string="Locations",
        check_company=True,
        domain="[('usage', '=', 'internal'), ('company_id', 'in', [company_id, False])]",
        help="A product is followed from the moment it has stock in one of these locations. "
        "Leave empty to follow all the products of the store.",
    )
    categ_ids = fields.Many2many(
        "product.category",
        string="Product Categories",
        help="Only the products of these categories and of their subcategories. Leave empty for all.",
    )
    pricelist_id = fields.Many2one(
        "product.pricelist",
        string="Price List",
        ondelete="restrict",
        check_company=True,
        help="The price list used at the cash register of the store. Leave empty to print the sales price.",
    )
    lang = fields.Selection(
        lambda self: self.env["res.lang"].get_installed(),
        string="Label Language",
        required=True,
        default=lambda self: self.env.lang or "en_US",
    )
    layout_id = fields.Many2one(
        "ir.actions.report",
        string="Label Layout",
        domain="[('model', '=', 'product.product.label')]",
        default=lambda self: self._default_layout_id(),
        help="Layout proposed when the labels of the store are printed.",
    )
    currency_id = fields.Many2one("res.currency", compute="_compute_currency_id")
    date_checked = fields.Datetime(
        "Price Rules Checked On",
        readonly=True,
        copy=False,
        help="The price rules that started or ended up to this moment are already in the queue.",
    )
    to_print_count = fields.Integer("Labels to Print", compute="_compute_to_print_count")
    pending_count = fields.Integer("Checks in Progress", compute="_compute_pending_count")

    @api.depends("pricelist_id.currency_id", "company_id.currency_id")
    def _compute_currency_id(self):
        for shop in self:
            shop.currency_id = shop.pricelist_id.currency_id or shop.company_id.currency_id

    def _compute_to_print_count(self):
        counts = dict(
            self.env["product.label.queue"]._read_group(
                [("shop_id", "in", self.ids), ("state", "=", "to_print")], ["shop_id"], ["__count"]
            )
        )
        for shop in self:
            shop.to_print_count = counts.get(shop, 0)

    def _compute_pending_count(self):
        counts = dict(
            self.env["product.label.change"].sudo()._read_group([("shop_id", "in", self.ids)], ["shop_id"], ["__count"])
        )
        for shop in self:
            shop.pending_count = counts.get(shop, 0)

    @api.model_create_multi
    def create(self, vals_list):
        shops = super().create(vals_list)
        self.env.transaction.invalidate_ormcache()
        return shops

    def write(self, vals):
        res = super().write(vals)
        if {"state", "active"} & vals.keys():
            self.env.transaction.invalidate_ormcache()
        if self._get_check_fields() & vals.keys():
            self.filtered(lambda shop: shop.state == "running" and shop.active)._queue_full_check()
        return res

    def unlink(self):
        res = super().unlink()
        self.env.transaction.invalidate_ormcache()
        return res

    @api.model
    def _get_check_fields(self):
        """Settings that change the products or the values of the labels"""
        return {"active", "company_id", "location_ids", "categ_ids", "pricelist_id", "lang"}

    @api.model
    @api.ormcache()
    def _is_queue_enabled(self):
        """Without a running store the changes of the products are not recorded at all"""
        return bool(self.sudo().search_count([("state", "=", "running")], limit=1))

    # ---------------------------------------------------------------------------------------------
    # Actions
    # ---------------------------------------------------------------------------------------------

    def action_start(self):
        """The labels on the shelf are correct: only the next changes come in the queue"""
        return self._start(baseline=True)

    def action_start_print_all(self):
        """The labels on the shelf are not known: all of them come in the queue"""
        return self._start(baseline=False)

    def _start(self, baseline):
        self.check_access("write")
        self.write({"state": "running", "date_checked": fields.Datetime.now()})
        if not baseline:
            # a store started again: the labels printed before the stop come in the queue too
            lines = self.env["product.label.queue"].sudo().search([("shop_id", "in", self.ids)])
            lines.filtered("is_printed").write({"is_printed": False, "change_date": fields.Datetime.now()})
        self._queue_full_check(baseline=baseline)
        return True

    def action_stop(self):
        self.write({"state": "draft"})
        self.env["product.label.change"].sudo().search([("shop_id", "in", self.ids)]).unlink()
        return True

    def action_check_now(self):
        self.check_access("write")
        self.filtered(lambda shop: shop.state == "running")._queue_full_check()
        return True

    def action_view_queue(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("deltatech_price_change_label.action_product_label_queue")
        action["domain"] = [("shop_id", "=", self.id)]
        return action

    # ---------------------------------------------------------------------------------------------
    # Products and label values
    # ---------------------------------------------------------------------------------------------

    def _get_product_domain(self):
        """Products that can have a label in the store"""
        self.ensure_one()
        domain = Domain("sale_ok", "=", True) & Domain("type", "!=", "service")
        domain &= Domain("company_id", "=", False) | Domain("company_id", "parent_of", self.company_id.id)
        if self.categ_ids:
            domain &= Domain("categ_id", "child_of", self.categ_ids.ids)
        return domain

    def _get_stock_locations(self, products):
        """The location with the largest stock of each product, among the locations of the store"""
        self.ensure_one()
        if not self.location_ids or not products:
            return {}
        # a location shared between companies can have locations of another company under it
        company_domain = self.env["stock.location"]._check_company_domain(self.company_id)
        locations = (
            self.env["stock.location"]
            .sudo()
            .with_context(active_test=False)
            .search(Domain("id", "child_of", self.location_ids.ids) & Domain(company_domain))
        )
        groups = (
            self.env["stock.quant"]
            .sudo()
            ._read_group(
                [
                    ("product_id", "in", products.ids),
                    ("location_id", "in", locations.ids),
                    ("quantity", ">", 0),
                ],
                ["product_id", "location_id"],
                ["quantity:sum"],
            )
        )
        result = {}
        for product, location, _quantity in sorted(groups, key=lambda group: group[2]):
            result[product.id] = location.id
        return result

    def _get_pricelist_ids(self):
        """The price list of the store and the ones it is based on"""
        self.ensure_one()
        result = set()
        new_ids = set(self.pricelist_id.ids)
        while new_ids:
            result |= new_ids
            items = (
                self.env["product.pricelist.item"]
                .sudo()
                ._read_group(
                    [("pricelist_id", "in", list(new_ids)), ("base_pricelist_id", "!=", False)], ["base_pricelist_id"]
                )
            )
            new_ids = {pricelist.id for (pricelist,) in items} - result
        return result

    def _get_label_values(self, products, date=None):
        """Values printed on the labels: {product_id: values}.

        The price is computed for all the products at once; the taxes, the price per unit and the deposit
        are the ones of the label wizard, so the queue and the printed label can not differ."""
        self.ensure_one()
        shop = self.sudo().with_company(self.company_id).with_context(lang=self.lang, display_default_code=False)
        products = products.with_env(shop.env)
        pricelist = shop.pricelist_id
        if pricelist:
            prices = pricelist._get_products_price(products, quantity=1, date=date or fields.Datetime.now())
        else:
            prices = {product.id: product.lst_price for product in products}
        label = shop.env["product.product.label"].new({"pricelist_id": pricelist.id})
        LabelLine = shop.env["product.product.label.line"]
        result = {}
        for product in products:
            line = LabelLine.new({"label_id": label, "product_id": product.id, "price": prices[product.id]})
            result[product.id] = {
                "label_name": product.display_name,
                "label_code": product.default_code or False,
                "label_barcode": product.barcode or False,
                "price": line.price_incl,
                "unit_price": line.unit_price_incl,
                "deposit": line.deposit,
            }
        return result

    # ---------------------------------------------------------------------------------------------
    # Checks
    # ---------------------------------------------------------------------------------------------

    def _queue_products(self, product_ids, baseline=False):
        """Split the products in small checks, processed by the scheduled action"""
        Change = self.env["product.label.change"].sudo()
        size = Change._get_batch_size()
        Change.create(
            [
                {"shop_id": shop.id, "product_ids": product_ids[start : start + size], "baseline": baseline}
                for shop in self
                for start in range(0, len(product_ids), size)
            ]
        )
        if product_ids:
            Change._trigger_cron()

    def _queue_full_check(self, baseline=False):
        """Check all the products of the stores, and the lines whose product left the store"""
        for shop in self:
            product_ids = set(self.env["product.product"].sudo().search(shop._get_product_domain()).ids)
            lines = self.env["product.label.queue"].sudo().search_fetch([("shop_id", "=", shop.id)], ["product_id"])
            product_ids.update(lines.product_id.ids)
            shop._queue_products(sorted(product_ids), baseline=baseline)

    def _check_products(self, products, baseline=False):
        """Compare the labels on the shelf with the current values; `products` is a small batch"""
        self.ensure_one()
        Queue = self.env["product.label.queue"].sudo()
        now = fields.Datetime.now()
        lines = {
            line.product_id.id: line
            for line in Queue.search([("shop_id", "=", self.id), ("product_id", "in", products.ids)])
        }
        products = (
            self.env["product.product"].sudo().search(self._get_product_domain() & Domain("id", "in", products.ids))
        )
        locations = self._get_stock_locations(products)
        if self.location_ids:
            products = products.filtered(lambda product: product.id in lines or product.id in locations)
        # the products that left the store have no label any more
        Queue.browse([line.id for product_id, line in lines.items() if product_id not in products._ids]).unlink()

        vals_list = []
        for product_id, values in self._get_label_values(products, now).items():
            line = lines.get(product_id)
            if locations.get(product_id):
                values["location_id"] = locations[product_id]
            if baseline:
                values.update(Queue._get_printed_values(values, now))
            if line:
                line._update_values(values, now)
            else:
                vals_list.append({"shop_id": self.id, "product_id": product_id, "change_date": now, **values})
        Queue.create(vals_list)

    def _mark_printed(self, products):
        """The labels of the products were printed now, with the current values"""
        self.ensure_one()
        self.check_access("read")
        Queue = self.env["product.label.queue"].sudo()
        lines = Queue.search([("shop_id", "=", self.id), ("product_id", "in", products.ids)])
        now = fields.Datetime.now()
        label_values = self._get_label_values(lines.product_id, now)
        for line in lines:
            values = label_values[line.product_id.id]
            line.write({**values, **Queue._get_printed_values(values, now)})
