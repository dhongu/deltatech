# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import Command, api, fields, models
from odoo.exceptions import UserError, ValidationError

DEFAULT_QUANTITIES = (1, 10, 50, 100, 500)
MAX_QUANTITIES = 12


class MrpBomVendorCost(models.TransientModel):
    _name = "mrp.bom.vendor.cost"
    _description = "BoM Cost at Vendor Prices"

    bom_id = fields.Many2one("mrp.bom", string="Bill of Materials", required=True, readonly=True)
    company_id = fields.Many2one("res.company", compute="_compute_company_id")
    currency_id = fields.Many2one("res.currency", related="company_id.currency_id")
    product_tmpl_id = fields.Many2one(related="bom_id.product_tmpl_id", string="Product Template")
    bom_product_id = fields.Many2one(related="bom_id.product_id")
    product_id = fields.Many2one(
        "product.product",
        string="Product",
        required=True,
        compute="_compute_product_id",
        store=True,
        precompute=True,
        readonly=False,
        domain="[('product_tmpl_id', '=', product_tmpl_id)]",
    )
    quantity = fields.Float(
        string="Batch Quantity",
        digits="Product Unit",
        required=True,
        compute="_compute_quantity",
        store=True,
        precompute=True,
        readonly=False,
    )
    uom_id = fields.Many2one(related="bom_id.uom_id")
    date = fields.Date(
        required=True,
        default=fields.Date.context_today,
        help="Date of the vendor prices and of the exchange rates.",
    )
    subassembly_mode = fields.Selection(
        [
            ("bom", "Own bill of materials"),
            ("vendor", "Vendor price, if there is one"),
            ("purchase", "Always purchased"),
        ],
        string="Subassemblies",
        required=True,
        default="bom",
        help="How the components with their own bill of materials are priced. Kits and subcontracted products always "
        "use their bill of materials.",
    )
    line_ids = fields.One2many(
        "mrp.bom.vendor.cost.line", "wizard_id", string="Costs", compute="_compute_cost", store=True
    )
    quantity_ids = fields.One2many(
        "mrp.bom.vendor.cost.quantity",
        "wizard_id",
        string="Quantities",
        default=lambda self: [Command.create({"quantity": quantity}) for quantity in DEFAULT_QUANTITIES],
    )
    byproduct_cost = fields.Monetary(string="By-products Share", compute="_compute_cost", store=True)
    total_cost = fields.Monetary(string="Batch Cost", compute="_compute_cost", store=True)
    unit_cost = fields.Float(
        min_display_digits="Product Price",
        compute="_compute_cost",
        store=True,
        help="Cost of one unit of the bill of materials.",
    )
    standard_price = fields.Float(
        string="Current Cost",
        min_display_digits="Product Price",
        compute="_compute_standard_price",
        help="Current cost price of the product, in the unit of the bill of materials.",
    )
    missing_vendor = fields.Char(compute="_compute_warnings")
    below_min = fields.Char(compute="_compute_warnings")
    can_set_cost = fields.Boolean(compute="_compute_can_set_cost")

    @api.model
    def _get_option_fields(self):
        """Fields of the wizard that change the cost, sent as options to the bill of materials"""
        return ["date", "subassembly_mode"]

    def _get_options(self):
        self.ensure_one()
        options = {name: self[name] for name in self._get_option_fields()}
        options["date"] = options["date"] or fields.Date.context_today(self)
        return options

    @api.depends("bom_id")
    def _compute_company_id(self):
        for wizard in self:
            wizard.company_id = wizard.bom_id.company_id or self.env.company

    @api.depends("bom_id")
    def _compute_product_id(self):
        for wizard in self:
            wizard.product_id = wizard.bom_id.product_id or wizard.bom_id.product_tmpl_id.product_variant_id

    @api.depends("bom_id")
    def _compute_quantity(self):
        for wizard in self:
            wizard.quantity = wizard.bom_id.product_qty

    @api.depends(lambda self: ["bom_id", "product_id", "quantity", *self._get_option_fields()])
    def _compute_cost(self):
        for wizard in self:
            lines, byproducts, total = [], 0.0, 0.0
            if wizard.bom_id and wizard.product_id:
                result = wizard.bom_id._get_vendor_cost(wizard.product_id, wizard.quantity, wizard._get_options())
                lines, byproducts, total = result["lines"], result["byproducts"], result["total"]
            gross = total + byproducts
            for line in lines:
                line["weight"] = line["cost"] / gross if gross else 0.0
            wizard.line_ids = [Command.clear()] + [Command.create(line) for line in lines]
            wizard.byproduct_cost = -byproducts
            wizard.total_cost = total
            wizard.unit_cost = total / wizard.quantity if wizard.quantity > 0 else 0.0

    @api.depends("product_id", "bom_id")
    def _compute_standard_price(self):
        for wizard in self:
            product = wizard.product_id.with_company(wizard.company_id)
            wizard.standard_price = product.uom_id._compute_price(product.standard_price, wizard.uom_id)

    @api.depends("line_ids.state")
    def _compute_warnings(self):
        for wizard in self:
            missing = wizard.line_ids.filtered(lambda line: line.state in ("no_vendor", "no_price"))
            below = wizard.line_ids.filtered(lambda line: line.state == "below_min")
            wizard.missing_vendor = ", ".join(missing.mapped("name"))
            wizard.below_min = ", ".join(below.mapped("name"))

    @api.depends("product_id", "company_id")
    @api.depends_context("uid")
    def _compute_can_set_cost(self):
        for wizard in self:
            product = wizard.product_id.with_company(wizard.company_id)
            # same rule as the standard "Compute Price from BoM"
            fifo = product.valuation == "real_time" and product.cost_method == "fifo"
            wizard.can_set_cost = product and not fifo and product.has_access("write")

    @api.constrains("quantity_ids")
    def _check_quantity_ids(self):
        for wizard in self:
            if len(wizard.quantity_ids) > MAX_QUANTITIES:
                raise ValidationError(self.env._("You can compare at most %s quantities.", MAX_QUANTITIES))

    def action_set_standard_price(self):
        self.ensure_one()
        if not self.env.user.has_group("mrp.group_mrp_manager"):
            raise UserError(self.env._("Only a manufacturing administrator can set the cost price."))
        if not self.can_set_cost:
            raise UserError(
                self.env._(
                    "The cost price cannot be set: the product is valued by FIFO or you are not allowed to change products."
                )
            )
        if self.currency_id.compare_amounts(self.total_cost, 0) <= 0:
            raise UserError(self.env._("The calculated cost is zero, so it cannot be set as cost price."))
        product = self.product_id.with_company(self.company_id)
        product.standard_price = self.uom_id._compute_price(self.unit_cost, product.uom_id)
        return {"type": "ir.actions.act_window_close"}


class MrpBomVendorCostLine(models.TransientModel):
    _name = "mrp.bom.vendor.cost.line"
    _description = "BoM Cost at Vendor Prices Line"

    wizard_id = fields.Many2one("mrp.bom.vendor.cost", required=True, ondelete="cascade", index=True)
    company_currency_id = fields.Many2one(related="wizard_id.currency_id", string="Company Currency")
    line_type = fields.Selection(
        [
            ("component", "Component"),
            ("subcontract", "Subcontracting"),
            ("operation", "Operation"),
            ("other", "Other Costs"),
        ],
        string="Type",
        required=True,
    )
    name = fields.Char(string="Description")
    product_id = fields.Many2one("product.product", string="Product")
    quantity = fields.Float(digits="Product Unit")
    uom_id = fields.Many2one("uom.uom", string="Unit")
    partner_id = fields.Many2one("res.partner", string="Vendor")
    min_qty = fields.Float(string="From Quantity", digits="Product Unit")
    seller_uom_id = fields.Many2one("uom.uom", string="Vendor Unit")
    seller_currency_id = fields.Many2one("res.currency", string="Vendor Currency")
    seller_price = fields.Float(string="Price", min_display_digits="Product Price")
    discount = fields.Float(string="Discount (%)", digits="Discount")
    unit_cost = fields.Float(min_display_digits="Product Price")
    cost = fields.Monetary(currency_field="company_currency_id")
    weight = fields.Float(string="Share")
    state = fields.Selection(
        [
            ("vendor", "Vendor price"),
            ("last_purchase", "Last purchase price"),
            ("below_min", "Below the first price break"),
            ("no_price", "Vendor without price"),
            ("no_vendor", "No vendor"),
        ],
        string="Price Source",
    )


class MrpBomVendorCostQuantity(models.TransientModel):
    _name = "mrp.bom.vendor.cost.quantity"
    _description = "BoM Cost at Vendor Prices by Quantity"
    _order = "quantity, id"

    wizard_id = fields.Many2one("mrp.bom.vendor.cost", required=True, ondelete="cascade", index=True)
    currency_id = fields.Many2one(related="wizard_id.currency_id")
    quantity = fields.Float(digits="Product Unit", required=True, default=1.0)
    total_cost = fields.Monetary(string="Batch Cost", compute="_compute_cost")
    unit_cost = fields.Float(min_display_digits="Product Price", compute="_compute_cost")
    price_changes = fields.Char(
        compute="_compute_cost",
        help="Components bought at another vendor price than for the previous quantity.",
    )

    @api.depends(
        lambda self: [
            "quantity",
            "wizard_id.quantity_ids.quantity",
            "wizard_id.bom_id",
            "wizard_id.product_id",
            *(f"wizard_id.{name}" for name in self.env["mrp.bom.vendor.cost"]._get_option_fields()),
        ]
    )
    def _compute_cost(self):
        self.total_cost = 0.0
        self.unit_cost = 0.0
        self.price_changes = False
        for wizard in self.wizard_id:
            if not wizard.bom_id or not wizard.product_id:
                continue
            options, previous = wizard._get_options(), None
            for row in (wizard.quantity_ids | self.filtered(lambda r, w=wizard: r.wizard_id == w)).sorted("quantity"):
                if row.quantity <= 0:
                    continue
                result = wizard.bom_id._get_vendor_cost(wizard.product_id, row.quantity, options)
                price_fields = ("partner_id", "min_qty", "seller_uom_id", "seller_currency_id", "seller_price")
                sellers = {
                    (line["line_type"], line["product_id"]): ([line[f] for f in price_fields], line["name"])
                    for line in result["lines"]
                    if line.get("product_id")
                }
                row.total_cost = result["total"]
                row.unit_cost = result["total"] / row.quantity
                if previous is not None:
                    changed = [
                        name for key, (seller, name) in sellers.items() if previous.get(key, (False,))[0] != seller
                    ]
                    row.price_changes = ", ".join(changed)
                previous = sellers
