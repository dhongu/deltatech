# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from datetime import timedelta

from odoo import api, fields, models
from odoo.fields import Domain


class ProductLabelChange(models.Model):
    """What has to be checked, written by the changes and consumed by the scheduled action.

    One row for each write, whatever the number of products: the save computes no price and does not
    touch the lines of the queue, so it does not wait for the scheduled action.

    - without a store: raw change, not yet split on stores;
    - with a store: a batch of products (`product_ids`) to check in that store."""

    _name = "product.label.change"
    _description = "Label Change to Check"
    _order = "id"

    shop_id = fields.Many2one("product.label.shop", index=True, ondelete="cascade")
    baseline = fields.Boolean(help="The current values are the ones of the labels on the shelf")
    # plain id: a foreign key would lock the price list
    pricelist_ref = fields.Integer(help="Price list of the changed rules; 0 when the product itself changed")
    all_products = fields.Boolean()
    categ_ids = fields.Json()
    template_ids = fields.Json()
    product_ids = fields.Json()

    @api.model
    def _get_batch_size(self):
        """Products checked in one transaction"""
        return 500

    # ---------------------------------------------------------------------------------------------
    # Recording
    # ---------------------------------------------------------------------------------------------

    @api.model
    def _record_changes(self, vals_list):
        """Called from the create / write of the products and of the price rules: it must stay cheap"""
        if not vals_list or not self.env["product.label.shop"]._is_queue_enabled():
            return
        self.sudo().create(vals_list)
        self._trigger_cron()

    @api.model
    def _trigger_cron(self, dates=None):
        """Wake up the scheduled action, now or at some dates, once in a transaction"""
        cron = self.env.ref("deltatech_price_change_label.ir_cron_label_queue", raise_if_not_found=False)
        if not cron:
            return
        done = self.env.cr.precommit.data.setdefault("deltatech_price_change_label.triggers", set())
        if dates is None:
            if "now" not in done:
                done.add("now")
                cron.sudo()._trigger()
            return
        dates = set(dates) - done
        if not dates:
            return
        done |= dates
        triggers = (
            self.env["ir.cron.trigger"].sudo().search([("cron_id", "=", cron.id), ("call_at", "in", list(dates))])
        )
        dates -= set(triggers.mapped("call_at"))
        if dates:
            cron.sudo()._trigger(at=sorted(dates))

    # ---------------------------------------------------------------------------------------------
    # Processing
    # ---------------------------------------------------------------------------------------------

    @api.model
    def _cron_process(self):
        while True:
            processed, remaining = self._process_batch()
            time_left = self.env["ir.cron"]._commit_progress(processed, remaining=remaining)
            if not remaining or not time_left:
                break

    @api.model
    def _cron_full_check(self):
        """Once a day: what no change announces (cost, exchange rates, stock, translations...)"""
        shops = self.env["product.label.shop"].search([("state", "=", "running")])
        shops._queue_full_check()

    @api.model
    def _process_batch(self):
        """One short transaction: (checked, still to check)"""
        shops = self.env["product.label.shop"].search([("state", "=", "running")])
        if not shops:
            self.search([], limit=10000).unlink()
            return 0, 0
        self._register_dated_rules(shops)
        self._split_changes(shops)
        change = self.search([("shop_id", "in", shops.ids)], limit=1)
        if change:
            products = self.env["product.product"].browse(change.product_ids).exists()
            change.shop_id._check_products(products, baseline=change.baseline)
            change.unlink()
        # the raw changes over the limit of one split wait for the next batch
        return len(change), self.search_count([("shop_id", "in", [*shops.ids, False])])

    @api.model
    def _register_dated_rules(self, shops):
        """The rules that started or ended since the last check"""
        now = fields.Datetime.now()
        # a rule is valid from date_start to date_end, both included
        since = min(shop.date_checked or now for shop in shops)
        if since >= now:
            return
        pricelist_ids = set().union(*(shop._get_pricelist_ids() for shop in shops))
        if pricelist_ids:
            started = Domain("date_start", ">", since) & Domain("date_start", "<=", now)
            ended = Domain("date_end", ">=", since) & Domain("date_end", "<", now)
            items = self.env["product.pricelist.item"].search(
                Domain("pricelist_id", "in", list(pricelist_ids)) & (started | ended)
            )
            self.create(items._get_label_changes())
        shops.date_checked = now

    @api.model
    def _split_changes(self, shops):
        """Turn the raw changes into batches of products for each store"""
        changes = self.search([("shop_id", "=", False)], limit=5000)
        if not changes:
            return
        for shop in shops:
            pricelist_ids = shop._get_pricelist_ids() | {0}
            concerned = changes.filtered(lambda change, ids=pricelist_ids: change.pricelist_ref in ids)
            if not concerned:
                continue
            if any(concerned.mapped("all_products")):
                shop._queue_full_check()
                continue

            def collect(name, records=concerned):
                return sorted({res_id for change in records for res_id in change[name] or []})

            domain = Domain("id", "in", collect("product_ids")) | Domain(
                "product_tmpl_id", "in", collect("template_ids")
            )
            categ_ids = collect("categ_ids")
            if categ_ids:
                domain |= Domain("categ_id", "child_of", categ_ids)
            products = self.env["product.product"].with_context(active_test=False).search(domain)
            # the products that are not in the store and have no label need no check
            in_shop = products.with_context(active_test=True).search(
                shop._get_product_domain() & Domain("id", "in", products.ids)
            )
            lines = self.env["product.label.queue"].search(
                [("shop_id", "=", shop.id), ("product_id", "in", products.ids)]
            )
            shop._queue_products(sorted({*in_shop.ids, *lines.product_id.ids}))
        changes.unlink()

    @api.model
    def _get_rule_dates(self, items):
        """The future moments when the rules start or end"""
        now = fields.Datetime.now()
        dates = {item.date_start for item in items if item.date_start}
        dates |= {item.date_end + timedelta(seconds=1) for item in items if item.date_end}
        return {date for date in dates if date > now}
