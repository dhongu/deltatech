from odoo import models

PRICE_FIELDS = {"list_price", "standard_price"}


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def write(self, vals):
        # `list_price`/`standard_price` do bump the template's write_date, but a POS session
        # that is already open never re-runs the write_date-based sync (see
        # data_service.js loadInitialData()) — F5 just returns the cached IndexedDB data.
        # Push the fresh price explicitly, same bus pattern deltatech_pos_stock uses for stock.
        templates_to_notify = (
            self.filtered("available_in_pos") if PRICE_FIELDS & vals.keys() else self.env["product.template"]
        )
        res = super().write(vals)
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
        tax_model = self.env["account.tax"].sudo()
        taxes_by_company = {}
        for config in sessions.config_id:
            templates = self.filtered(lambda t, c=config: not t.company_id or t.company_id == c.company_id)
            if not templates:
                continue
            # Read in the session's company, not the writer's: the cost is company-dependent
            # and the core loader filters taxes on env.company (#4655). sudo, because the
            # writer may have no access to that company.
            company = config.company_id
            templates = templates.sudo().with_company(company)
            data = templates._load_pos_data_read(templates, config)
            if data:
                if company not in taxes_by_company:
                    taxes_by_company[company] = set(tax_model.search(tax_model._check_company_domain(company)).ids)
                company_taxes = taxes_by_company[company]
                for record in data:
                    record["taxes_id"] = [tax_id for tax_id in record.get("taxes_id", []) if tax_id in company_taxes]
                config._notify("PRICE_SYNCHRONISATION", {"product.template": data})
