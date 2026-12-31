from odoo import models

PRICE_FIELDS = {"list_price", "standard_price"}


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def write(self, vals):
        # `list_price`/`standard_price` do bump the template's write_date, but a POS session
        # that is already open never re-runs the write_date-based sync (see
        # pos_data_plugin.js loadInitialData()) — F5 just returns the cached IndexedDB data.
        # Push the fresh price explicitly, same bus pattern deltatech_pos_stock uses for stock.
        templates_to_notify = (
            self.filtered("available_in_pos") if PRICE_FIELDS & vals.keys() else self.env["product.template"]
        )
        # A template standard_price write reaches product.product.write through the
        # inverse; tell the variant hook to stay quiet, the template notifies once (#4106).
        res = super(ProductTemplate, self.with_context(pos_price_sync_skip_variant=True)).write(vals)
        templates_to_notify._notify_pos_price_change()
        return res

    def _notify_pos_price_change(self):
        if not self:
            return
        domain = [("state", "=", "opened")]
        # Shared templates (no company) go to every open session; company-specific
        # ones only to the sessions of their company. Filter per config, so a mixed
        # batch does not drop the shared templates for the other companies.
        if all(tmpl.company_id for tmpl in self):
            domain.append(("company_id", "in", self.company_id.ids))
        sessions = self.env["pos.session"].sudo().search(domain)
        for config in sessions.config_id:
            templates = self.filtered(lambda t, c=config: not t.company_id or t.company_id == c.company_id)
            if not templates:
                continue
            # Read in the destination config's company: standard_price is company-dependent and
            # the core loader filters taxes on env.company, so reading in the writer's company
            # would push company A's cost/taxes to the POS of company B (#4105). sudo() because
            # the writer may not have access to that company; these are the same values the
            # destination POS loads anyway, and company-restricted templates are filtered above.
            company = config.company_id
            loader = self.env["product.template"].sudo().with_company(company)
            data = loader._load_pos_data_read(templates.sudo().with_company(company), config)
            if not data:
                continue
            payload = {"product.template": data}
            # The order line cost (pos_order_line.getTotalCost) reads product.product.standard_price,
            # the company-dependent value the variant owns: push the variants too (#4106).
            variants = templates.sudo().with_company(company).product_variant_ids
            if variants:
                variant_loader = self.env["product.product"].sudo().with_company(company)
                payload["product.product"] = variant_loader._load_pos_data_read(variants, config)
            config._notify("PRICE_SYNCHRONISATION", payload)
