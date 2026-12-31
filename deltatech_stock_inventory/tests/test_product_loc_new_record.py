# ©  2015-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com>
# See README.rst file on addons root folder for license details

from odoo.tests import Form
from odoo.tests.common import TransactionCase


class TestProductLocNewRecord(TransactionCase):
    def test_compute_loc_on_unsaved_product(self):
        # the rack / row / shelf / case are computed in the form, before the product is saved:
        # the search must not receive the NewId of the record
        # the fields are in the form only with "Show manual location fields"
        self.env.user.group_ids |= self.env.ref("deltatech_stock_inventory.group_show_manual_location_fields")
        with self.assertNoLogs("odoo.domains", level="WARNING"):
            with Form(self.env["product.template"]) as form:
                form.name = "Unsaved product location"
                self.assertFalse(form.loc_rack)
        template = form.save()
        # saving the form may already have created an empty position, so write through the field
        template.loc_rack = "R1"
        template.invalidate_recordset(["loc_rack"])
        self.assertEqual(template.loc_rack, "R1")

    def test_loc_without_context_in_another_company(self):
        # without warehouse / location in the context, the position is read where it was saved
        company = self.env["res.company"].create({"name": "Loc Company"})
        self.env.user.company_ids |= company
        env = self.env(context=dict(self.env.context, allowed_company_ids=company.ids))
        warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        if not warehouse:
            warehouse = env["stock.warehouse"].create({"name": "Loc WH", "code": "LOCW", "company_id": company.id})
        template = env["product.template"].create({"name": "Other company location"})
        template.loc_rack = "R9"
        template.invalidate_recordset(["loc_rack"])
        self.assertEqual(template.loc_rack, "R9")
        position = env["product.warehouse.location"].search([("product_id", "=", template.id)])
        self.assertEqual(position.warehouse_id, warehouse)
