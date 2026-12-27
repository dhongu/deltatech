# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class ProductLabelQueue(models.Model):
    _name = "product.label.queue"
    _description = "Shelf Label"
    _check_company_auto = True
    _order = "shop_id, location_id, label_name, id"
    _rec_name = "label_name"

    shop_id = fields.Many2one("product.label.shop", "Store", required=True, ondelete="cascade", readonly=True)
    company_id = fields.Many2one(related="shop_id.company_id", store=True, index=True)
    currency_id = fields.Many2one(related="shop_id.currency_id")
    product_id = fields.Many2one(
        "product.product",
        "Product",
        required=True,
        index=True,
        ondelete="cascade",
        readonly=True,
        check_company=True,
    )
    location_id = fields.Many2one("stock.location", "Location", ondelete="set null", readonly=True, check_company=True)

    label_name = fields.Char("Name", readonly=True)
    label_code = fields.Char("Internal Reference", readonly=True)
    label_barcode = fields.Char("Barcode", readonly=True)
    price = fields.Float("New Price", digits="Product Price", readonly=True, help="Including taxes")
    unit_price = fields.Float("New Unit Price", digits="Product Price", readonly=True)
    deposit = fields.Float("New Deposit", digits="Product Price", readonly=True)

    is_printed = fields.Boolean("Label on the Shelf", readonly=True)
    printed_name = fields.Char(readonly=True)
    printed_code = fields.Char("Printed Reference", readonly=True)
    printed_barcode = fields.Char(readonly=True)
    printed_price = fields.Float(digits="Product Price", readonly=True, help="Including taxes")
    printed_unit_price = fields.Float(digits="Product Price", readonly=True)
    printed_deposit = fields.Float(digits="Product Price", readonly=True)
    printed_date = fields.Datetime("Printed On", readonly=True)
    printed_uid = fields.Many2one("res.users", "Printed By", readonly=True)
    change_date = fields.Datetime("Changed On", readonly=True, help="When the label came in the queue")

    price_changed = fields.Boolean(compute="_compute_state", store=True)
    name_changed = fields.Boolean(compute="_compute_state", store=True)
    barcode_changed = fields.Boolean(compute="_compute_state", store=True)
    state = fields.Selection(
        [("to_print", "To Print"), ("printed", "Printed")], compute="_compute_state", store=True, index=True
    )
    reason = fields.Char(compute="_compute_reason")

    _shop_product_uniq = models.Constraint(
        "unique(shop_id, product_id)", "A product has only one shelf label in each store."
    )

    @api.model
    def _get_label_fields(self):
        """Values of the label and the fields that keep the ones printed last"""
        return {
            "label_name": "printed_name",
            "label_code": "printed_code",
            "label_barcode": "printed_barcode",
            "price": "printed_price",
            "unit_price": "printed_unit_price",
            "deposit": "printed_deposit",
        }

    @api.model
    def _get_printed_values(self, values, date):
        printed = {target: values[source] for source, target in self._get_label_fields().items()}
        return {**printed, "is_printed": True, "printed_date": date, "printed_uid": self.env.uid}

    @api.depends(
        "is_printed",
        "label_name",
        "label_code",
        "label_barcode",
        "price",
        "unit_price",
        "deposit",
        "printed_name",
        "printed_code",
        "printed_barcode",
        "printed_price",
        "printed_unit_price",
        "printed_deposit",
    )
    def _compute_state(self):
        digits = self.env["decimal.precision"].precision_get("Product Price")

        def differs(line, *names):
            return any(float_compare(line[name], line[f"printed_{name}"], precision_digits=digits) for name in names)

        for line in self:
            printed = line.is_printed
            line.price_changed = printed and differs(line, "price", "unit_price", "deposit")
            line.name_changed = printed and (
                (line.label_name or "") != (line.printed_name or "")
                or (line.label_code or "") != (line.printed_code or "")
            )
            line.barcode_changed = printed and (line.label_barcode or "") != (line.printed_barcode or "")
            changed = line.price_changed or line.name_changed or line.barcode_changed
            line.state = "to_print" if changed or not printed else "printed"

    @api.depends("is_printed", "price_changed", "name_changed", "barcode_changed")
    @api.depends_context("lang")
    def _compute_reason(self):
        for line in self:
            reasons = []
            if not line.is_printed:
                reasons.append(self.env._("Not printed yet"))
            if line.price_changed:
                reasons.append(self.env._("Price"))
            if line.name_changed:
                reasons.append(self.env._("Name or reference"))
            if line.barcode_changed:
                reasons.append(self.env._("Barcode"))
            line.reason = ", ".join(reasons)

    def _update_values(self, values, date):
        """Write only what changed; the line closes by itself when the printed values are back"""
        self.ensure_one()
        changed = {}
        for name, value in values.items():
            field = self._fields[name]
            current = self[name].id if field.type == "many2one" else self[name]
            if field.type == "float":
                if not float_compare(current, value, precision_digits=field.get_digits(self.env)[1]):
                    continue
            elif (current or False) == (value or False):
                continue
            changed[name] = value
        if not changed:
            return
        old_state = self.state
        self.write(changed)
        if self.state == "to_print" and old_state != "to_print":
            self.change_date = date

    def action_print_labels(self):
        if not self:
            raise UserError(self.env._("Select the labels to print."))
        if len(self.shop_id) > 1:
            raise UserError(self.env._("Select the labels of a single store: each store has its price list."))
        shop = self.shop_id
        action = self.env["ir.actions.actions"]._for_xml_id(
            "deltatech_product_labels.action_action_product_product_label"
        )
        action["context"] = {"active_model": self._name, "active_ids": self.ids}
        if shop.layout_id:
            action["context"]["default_layout_id"] = shop.layout_id.id
        if shop.warehouse_id:
            action["context"]["warehouse"] = shop.warehouse_id.id
        return action

    def action_mark_printed(self):
        """The labels were printed in another way"""
        for shop, lines in self.grouped("shop_id").items():
            shop._mark_printed(lines.product_id)
        return True

    def action_reprint(self):
        """The label is lost or damaged: print it again, even if nothing changed"""
        self.check_access("read")
        lines = self.filtered("is_printed")
        lines.sudo().write({"is_printed": False, "change_date": fields.Datetime.now()})
        return True
