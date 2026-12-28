# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.safe_eval import safe_eval

from odoo.addons.base.models.ir_model import MODULE_UNINSTALL_FLAG


class Inventory(models.Model):
    _name = "stock.inventory"
    _description = "Inventory"
    _order = "date desc, id desc"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(
        "Inventory Reference",
        required=True,
        default=lambda self: self.env._("New"),
    )
    date = fields.Datetime(
        "Inventory Date",
        required=True,
        default=fields.Datetime.now,
        help="If the inventory adjustment is not validated, "
        "date at which the theoretical quantities have been checked.\n"
        "If the inventory adjustment is validated, date at which the inventory adjustment has been validated.",
    )
    line_ids = fields.One2many(
        "stock.inventory.line",
        "inventory_id",
        string="Inventories",
        copy=False,
    )
    move_ids = fields.One2many("stock.move", "inventory_id", string="Created Moves")
    state = fields.Selection(
        string="Status",
        selection=[
            ("draft", "Draft"),
            ("cancel", "Cancelled"),
            ("confirm", "In Progress"),
            ("counted", "Count Finished"),
            ("done", "Validated"),
        ],
        copy=False,
        index=True,
        readonly=True,
        tracking=True,
        default="draft",
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        index=True,
        required=True,
        default=lambda self: self.env.company,
    )
    location_ids = fields.Many2many(
        "stock.location",
        string="Locations",
        check_company=True,
        domain="[('company_id', '=', company_id), ('usage', 'in', ['internal', 'transit'])]",
    )
    product_ids = fields.Many2many(
        "product.product",
        string="Products",
        check_company=True,
        domain="[('is_storable', '=', True), '|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        help="Specify Products to focus your inventory on particular Products.",
    )
    start_empty = fields.Boolean("Empty Inventory", help="Allows to start with an empty inventory.")
    prefill_counted_quantity = fields.Selection(
        string="Counted Quantities",
        help="Allows to start with a pre-filled counted quantity for each lines or "
        "with all counted quantities set to zero.",
        default="counted",
        selection=[
            ("counted", "Default to stock on hand"),
            ("zero", "Default to zero"),
        ],
    )
    exhausted = fields.Boolean(
        "Include Exhausted Products",
        help="Include also products with quantity of 0",
    )
    lock_locations = fields.Boolean(
        tracking=True,
        help="While the inventory is in progress, the transfers in and out of its locations and of their "
        "children are refused, for all the products. Without locations, all the internal and transit "
        "locations of the company are locked. Validating or cancelling the inventory removes the lock.",
    )
    blind_count = fields.Boolean(
        tracking=True,
        help="While the inventory is in progress, the on hand quantity and the difference are hidden from "
        "the users who are not inventory administrators and from the printed count sheet, and all the "
        "counted quantities start from zero. The count must be finished before the validation.",
    )
    hide_theoretical = fields.Boolean(compute="_compute_hide_theoretical")
    split_inventory_id = fields.Many2one(
        "stock.inventory",
        "Split From",
        copy=False,
        readonly=True,
        index="btree_not_null",
        ondelete="set null",
        help="First inventory from which the not counted lines were moved to this one. "
        "The inventories split from each other do not lock each other.",
    )
    can_archive_svl = fields.Boolean(compute="_compute_archive_svl")
    archive_svl = fields.Boolean(string="Clear old valuation")

    @api.depends("blind_count", "state")
    @api.depends_context("uid")
    def _compute_hide_theoretical(self):
        is_manager = self.env.user.has_group("stock.group_stock_manager")
        for inventory in self:
            inventory.hide_theoretical = inventory.blind_count and inventory.state == "confirm" and not is_manager

    def _compute_archive_svl(self):
        get_str = self.env["ir.config_parameter"].sudo().get_str
        self.can_archive_svl = bool(safe_eval(get_str("inventory.can_archive_svl", "False")))

    @api.onchange("company_id")
    def _onchange_company_id(self):
        # If the multilocation group is not active, default the location to the one of the main
        # warehouse.

        if not self.env.user.has_groups("stock.group_stock_multi_locations"):
            warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.company_id.id)], limit=1)
            if warehouse:
                self.location_ids = warehouse.lot_stock_id

    def copy_data(self, default=None):
        name = self.env._("%s (copy)", self.name)
        default = dict(default or {}, name=name)
        return super().copy_data(default)

    def unlink(self):
        for inventory in self:
            if (
                inventory.state not in ("draft", "cancel")
                and not self.env.context.get(MODULE_UNINSTALL_FLAG, False)
                and not self.env.context.get("merge_inventory", False)
            ):
                raise UserError(
                    self.env._(
                        "You can only delete a draft inventory adjustment. "
                        "If the inventory adjustment is not done, you can cancel it."
                    )
                )
        return super().unlink()

    def action_validate(self):
        if not self.exists():
            return
        self.ensure_one()
        if self.blind_count and self.state == "confirm":
            raise UserError(self.env._("Finish the count of the inventory '%s' before validating it.", self.name))
        if self.state not in ("confirm", "counted"):
            raise UserError(
                self.env._(
                    "You can't validate the inventory '%s', maybe this inventory "
                    "has been already validated or isn't ready.",
                    self.name,
                )
            )
        inventory_lines = self.line_ids.filtered(
            lambda li: li.product_id.tracking in ["lot", "serial"]
            and not li.prod_lot_id
            and li.theoretical_qty != li.product_qty
        )
        lines = self.line_ids.filtered(
            lambda li: li.product_uom_id.compare(li.product_qty, 1) > 0
            and li.product_id.tracking == "serial"
            and li.prod_lot_id
        )
        if inventory_lines and not lines:
            raise UserError(self.env._("No lines"))
        #     wiz_lines = [
        #         (0, 0, {"product_id": product.id, "tracking": product.tracking})
        #         for product in inventory_lines.mapped("product_id")
        #     ]
        #     wiz = self.env["stock.track.confirmation"].create({"inventory_id": self.id, "tracking_line_ids": wiz_lines})
        #     return {
        #         "name": self.env._("Tracked Products in Inventory Adjustment"),
        #         "type": "ir.actions.act_window",
        #         "view_mode": "form",
        #         "views": [(False, "form")],
        #         "res_model": "stock.track.confirmation",
        #         "target": "new",
        #         "res_id": wiz.id,
        #     }
        quants = self.line_ids.get_quants()
        self._action_done()
        self.line_ids._check_company()
        self._check_company()
        quants.write({"inventory_quantity_set": False, "last_inventory_date": self.date})
        return True

    def _action_done(self):
        negative = next(
            (
                line
                for line in self.mapped("line_ids")
                if line.product_qty < 0 and line.product_qty != line.theoretical_qty
            ),
            False,
        )
        if negative:
            raise UserError(
                self.env._(
                    "You cannot set a negative product quantity in an inventory line:\n\t"
                    "%(product_name)s - qty: %(product_qty)s",
                    product_name=negative.product_id.display_name,
                    product_qty=negative.product_qty,
                )
            )
        self.action_check()
        self.write({"state": "done", "date": self.date})
        self.post_inventory()
        return True

    def post_inventory(self):
        # The inventory is posted as a single step which means quants cannot be moved  from an internal location to
        # another using an inventory as they will be moved to inventory loss, and other quants will be created to
        # the encoded quant location.
        # This is a normal behavior
        # as quants cannot be reuse from inventory location (users can still manually move the products before/after
        # the inventory if they want).

        # archive old SVL's and write new svl if checked
        # TODO: test and correct with storage stock sheet

        move_ids = self.mapped("move_ids").filtered(lambda move: move.state != "done")
        move_ids.picked = True
        move_ids._action_done()
        move_ids = self.mapped("move_ids").filtered(lambda move: move.state != "done")
        if move_ids:
            raise UserError(self.env._("Some products have not been moved. Please check the inventory moves."))
        return True

    def action_check(self):
        """Checks the inventory and computes the stock move to do"""
        for inventory in self.filtered(lambda x: x.state not in ("done", "cancel")):
            # first remove the existing stock moves linked to this inventory
            inventory.with_context(prefetch_fields=False).mapped("move_ids").unlink()
            inventory.line_ids._generate_moves()

    def action_cancel_draft(self):
        # A validated inventory has done stock moves: resetting it would delete its count
        # lines and make the document deletable, without reversing the stock adjustment.
        done_inventories = self.filtered(lambda inv: inv.state == "done")
        if done_inventories:
            raise UserError(
                self.env._(
                    "You cannot cancel or reset to draft the validated inventory adjustment(s): %s. "
                    "Their stock moves are already done; create a new inventory adjustment "
                    "to correct the quantities.",
                    ", ".join(done_inventories.mapped("display_name")),
                )
            )
        self._clear_pending_quant_counts()
        # întâi starea: liniile unei numărări terminate nu se pot șterge
        self.write({"state": "draft"})
        self.line_ids.unlink()

    def _clear_pending_quant_counts(self):
        """Renuntarea la un inventar in lucru renunta si la numararea lui de pe quant-uri.

        Pornirea si editarea liniilor scriu cantitatea numarata pe quant (inventory_quantity,
        inventory_quantity_set, user_id). Daca raman acolo dupa anulare, o aplicare ulterioara din
        ecranul standard de ajustari ar posta cantitatea abandonata intr-un document nou.
        Quant-urile numarate si de un alt inventar in lucru raman neatinse.
        """
        inventories = self.filtered(lambda inv: inv.state in ("confirm", "counted"))
        if not inventories:
            return
        quants = inventories.line_ids.get_quants()
        quants |= self.env["stock.quant"].search([("inventory_id", "in", inventories.ids)])
        if not quants:
            return
        other_lines = self.env["stock.inventory.line"].search(
            [
                ("inventory_id", "not in", inventories.ids),
                ("inventory_id.state", "in", ("confirm", "counted")),
                ("product_id", "in", quants.product_id.ids),
                ("location_id", "in", quants.location_id.ids),
            ]
        )
        quants -= other_lines.get_quants()
        quants.action_clear_inventory_quantity()

    def action_start(self):
        self.ensure_one()
        self._action_start()
        self._check_company()
        return self.action_open_inventory_lines()

    def action_finish_count(self):
        """Freeze the counted quantities, so that the differences can be checked before the validation."""
        for inventory in self:
            if inventory.state != "confirm":
                raise UserError(self.env._("The inventory '%s' is not in progress.", inventory.name))
            # numărarea oarbă pornește de la zero: o linie nenumărată ar scoate tot stocul la validare
            not_counted = inventory.line_ids.filtered(lambda line: not line.is_ok)
            if inventory.blind_count and not_counted:
                raise UserError(
                    self.env._(
                        "%(count)s lines are not counted yet, for example %(product)s in %(location)s. "
                        "Enter their quantity, or check Is Ok if there is nothing on the shelf.",
                        count=len(not_counted),
                        product=not_counted[0].product_id.display_name,
                        location=not_counted[0].location_id.display_name,
                    )
                )
        self.write({"state": "counted"})

    def action_resume_count(self):
        if not self.env.user.has_group("stock.group_stock_manager"):
            raise UserError(self.env._("Only an inventory administrator can resume a finished count."))
        for inventory in self:
            if inventory.state != "counted":
                raise UserError(self.env._("The count of the inventory '%s' is not finished.", inventory.name))
        self.write({"state": "confirm"})

    def _shares_lock_with(self, locking_inventory):
        """True if the moves of ``self`` pass the lock of ``locking_inventory``.

        An inventory passes its own lock and the lock of the inventories split from the same document.
        """
        if not self:
            return False
        inventory = self.sudo()
        return (inventory.split_inventory_id or inventory) == (
            locking_inventory.split_inventory_id or locking_inventory
        )

    def _prepare_location_lock(self):
        """Refuse to lock locations already locked and give the document a number for the lock message."""
        self.ensure_one()
        domain = (
            [("id", "child_of", self.location_ids.ids)]
            if self.location_ids
            else [("company_id", "=", self.company_id.id), ("usage", "in", ["internal", "transit"])]
        )
        locks = self.env["stock.location"].search(domain)._get_locking_inventories()
        if locks:
            location, inventories = next(iter(locks.items()))
            raise UserError(
                self.env._(
                    "Location %(location)s is already locked by the inventory %(inventory)s. "
                    "Validate or cancel that inventory, or start this one without locking the locations.",
                    location=location.display_name,
                    inventory=inventories[0].name,
                )
            )
        if self.name in ("/", self.env._("New")):
            self.name = self.env.ref("deltatech_stock_inventory.sequence_inventory_doc").next_by_id()

    def _action_start(self):
        """Confirms the Inventory Adjustment and generates its inventory lines
        if its state is draft and don't have already inventory lines (can happen
        with demo data or tests).
        """
        for inventory in self:
            if inventory.state != "draft":
                continue
            if inventory.lock_locations:
                inventory._prepare_location_lock()
            vals = {"state": "confirm", "date": inventory.date}
            if not inventory.line_ids and not inventory.start_empty:
                self.env["stock.inventory.line"].create(inventory._get_inventory_lines_values())
            inventory.write(vals)

            # completare qunaturi
            for line in inventory.line_ids:
                quants = line.get_quants()
                if not quants:
                    quants = self.env["stock.quant"].create(
                        {
                            "product_id": line.product_id.id,
                            "lot_id": line.prod_lot_id.id,
                            "owner_id": line.partner_id.id,
                            "location_id": line.location_id.id,
                            "package_id": line.package_id.id,
                        }
                    )
                for quant in quants:
                    quants.write(
                        {
                            "inventory_quantity": quant.quantity,
                            "inventory_date": vals["date"],
                            "user_id": self.env.user.id,
                        }
                    )

    def action_open_inventory_lines(self):
        self.ensure_one()
        action = {
            "type": "ir.actions.act_window",
            "view_mode": "list",
            "name": self.env._("Inventory Lines"),
            "res_model": "stock.inventory.line",
        }
        context = {
            "default_is_editable": True,
            "default_inventory_id": self.id,
            "default_company_id": self.company_id.id,
            "hide_theoretical": self.hide_theoretical,
        }
        if self.state in ("counted", "done"):
            context["default_is_editable"] = False
        # Define domains and context
        domain = [
            ("inventory_id", "=", self.id),
            ("location_id.usage", "in", ["internal", "transit"]),
        ]
        if self.location_ids:
            context["default_location_id"] = self.location_ids[0].id
            if len(self.location_ids) == 1:
                if not self.location_ids[0].child_ids:
                    context["readonly_location_id"] = True

        if self.product_ids:
            # no_create on product_id field
            action["view_id"] = self.env.ref("deltatech_stock_inventory.stock_inventory_line_tree_no_product_create").id
            if len(self.product_ids) == 1:
                context["default_product_id"] = self.product_ids[0].id
        else:
            # no product_ids => we're allowed to create new products in tree
            action["view_id"] = self.env.ref("deltatech_stock_inventory.stock_inventory_line_tree").id

        action["context"] = context
        action["domain"] = domain
        return action

    def action_view_related_move_lines(self):
        self.ensure_one()
        domain = [("move_id", "in", self.move_ids.ids)]
        action = {
            "name": self.env._("Product Moves"),
            "type": "ir.actions.act_window",
            "res_model": "stock.move.line",
            "view_type": "list",
            "view_mode": "list,form",
            "domain": domain,
        }
        return action

    def action_print(self):
        return self.env.ref("deltatech_stock_inventory.action_report_inventory").report_action(self)

    def _get_quantities(self):
        """Return quantities group by product_id, location_id, lot_id, package_id and owner_id

        :return: a dict with keys as tuple of group by and quantity as value
        :rtype: dict
        """
        self.ensure_one()
        if self.location_ids:
            domain_loc = [("id", "child_of", self.location_ids.ids)]
        else:
            domain_loc = [
                ("company_id", "=", self.company_id.id),
                ("usage", "in", ["internal", "transit"]),
            ]
        locations_ids = [loc["id"] for loc in self.env["stock.location"].search_read(domain_loc, ["id"])]

        domain = [
            ("company_id", "=", self.company_id.id),
            ("quantity", "!=", "0"),
            ("location_id", "in", locations_ids),
        ]
        if self.prefill_counted_quantity == "zero":
            domain.append(("product_id.active", "=", True))

        if self.product_ids:
            domain = fields.Domain.AND([domain, [("product_id", "in", self.product_ids.ids)]])

        group_by = ["product_id", "location_id", "lot_id", "package_id", "owner_id"]

        quants = self.env["stock.quant"]._read_group(domain, group_by, aggregates=("quantity:sum",))
        return quants

    def _get_exhausted_inventory_lines_vals(self, non_exhausted_set):
        """Return the values of the inventory lines to create if the user
        wants to include exhausted products. Exhausted products are products
        without quantities or quantity equal to 0.

        :param non_exhausted_set: set of tuple (product_id, location_id) of non exhausted product-location
        :return: a list containing the `stock.inventory.line` values to create
        :rtype: list
        """
        self.ensure_one()
        if self.product_ids:
            product_ids = self.product_ids.ids
        else:
            product_ids = self.env["product.product"].search_read(
                [
                    "|",
                    ("company_id", "=", self.company_id.id),
                    ("company_id", "=", False),
                    ("is_storable", "=", True),
                    ("active", "=", True),
                ],
                ["id"],
            )
            product_ids = [p["id"] for p in product_ids]

        if self.location_ids:
            location_ids = self.location_ids.ids
        else:
            location_ids = (
                self.env["stock.warehouse"].search([("company_id", "=", self.company_id.id)]).lot_stock_id.ids
            )

        vals = []
        for product_id in product_ids:
            for location_id in location_ids:
                if (product_id, location_id) not in non_exhausted_set:
                    vals.append(
                        {
                            "inventory_id": self.id,
                            "product_id": product_id,
                            "location_id": location_id,
                            "theoretical_qty": 0,
                        }
                    )
        return vals

    def _get_inventory_lines_values(self):
        """Return the values of the inventory lines to create for this inventory.

        :return: a list containing the `stock.inventory.line` values to create
        :rtype: list
        """
        self.ensure_one()
        quants_groups = self._get_quantities()
        vals = []
        product_ids = self.env["product.product"]
        for product, location, lot, package, owner, quantity in quants_groups:
            line_values = {
                "inventory_id": self.id,
                "product_qty": 0 if self.blind_count or self.prefill_counted_quantity == "zero" else quantity,
                "theoretical_qty": quantity,
                "prod_lot_id": lot.id,
                "partner_id": owner.id,
                "product_id": product.id,
                "location_id": location.id,
                "package_id": package.id,
                "product_uom_id": product.uom_id.id,
            }
            product_ids |= product
            vals.append(line_values)

        if self.exhausted:
            vals += self._get_exhausted_inventory_lines_vals({(loc["product_id"], loc["location_id"]) for loc in vals})
        return vals


# what the user enters on a line, frozen once the count is finished
COUNT_FIELDS = {
    "inventory_id",
    "product_id",
    "product_uom_id",
    "location_id",
    "prod_lot_id",
    "package_id",
    "partner_id",
    "product_qty",
    "standard_price",
    "is_ok",
}


class InventoryLine(models.Model):
    _name = "stock.inventory.line"
    _description = "Inventory Line"
    _order = "product_id, inventory_id, location_id, prod_lot_id"

    @api.model
    def _domain_location_id(self):
        if self.env.context.get("active_model") == "stock.inventory":
            inventory = self.env["stock.inventory"].browse(self.env.context.get("active_id"))
            if inventory.exists() and inventory.location_ids:
                return f"[('company_id', '=', company_id), ('usage', 'in', ['internal', 'transit']), ('id', 'child_of', {inventory.location_ids.ids})]"  # noqa E501
        return "[('company_id', '=', company_id), ('usage', 'in', ['internal', 'transit'])]"

    @api.model
    def _domain_product_id(self):
        if self.env.context.get("active_model") == "stock.inventory":
            inventory = self.env["stock.inventory"].browse(self.env.context.get("active_id"))
            if inventory.exists() and len(inventory.product_ids) > 1:
                return f"[('is_storable', '=', True), '|', ('company_id', '=', False), ('company_id', '=', company_id), ('id', 'in', {inventory.product_ids.ids})]"  # noqa E501
        return "[('is_storable', '=', True), '|', ('company_id', '=', False), ('company_id', '=', company_id)]"

    is_editable = fields.Boolean(compute="_compute_is_editable", help="Technical field to restrict editing.")
    is_price_editable = fields.Boolean(
        compute="_compute_is_price_editable", help="Technical field to restrict price editing."
    )
    inventory_id = fields.Many2one("stock.inventory", "Inventory", check_company=True, index=True, ondelete="cascade")

    # index=True: coloană FK spre res_partner pe tabela de linii de inventar, care crește cu
    # fiecare inventariere. Fără index, ștergerea/unificarea unui partener o scanează integral.
    partner_id = fields.Many2one("res.partner", "Owner", check_company=True, index=True)
    product_id = fields.Many2one(
        "product.product",
        "Product",
        check_company=True,
        domain=lambda self: self._domain_product_id(),
        index=True,
        required=True,
    )
    product_uom_id = fields.Many2one("uom.uom", "Product Unit of Measure", required=True, readonly=True)
    product_qty = fields.Float(
        "Counted Quantity",
        digits="Product Unit of Measure",
        default=0,
    )
    categ_id = fields.Many2one(related="product_id.categ_id", store=True)
    location_id = fields.Many2one(
        "stock.location",
        "Location",
        check_company=True,
        domain=lambda self: self._domain_location_id(),
        index=True,
        required=True,
    )
    package_id = fields.Many2one(
        "stock.package",
        "Pack",
        index=True,
        check_company=True,
        domain="[('location_id', '=', location_id)]",
    )
    prod_lot_id = fields.Many2one(
        "stock.lot",
        "Lot/Serial Number",
        check_company=True,
        domain="[('product_id','=',product_id), ('company_id', '=', company_id)]",
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        related="inventory_id.company_id",
        index=True,
        readonly=True,
        store=True,
    )
    state = fields.Selection(string="Status", related="inventory_id.state", store=True)
    theoretical_qty = fields.Float("Theoretical Quantity", digits="Product Unit of Measure", readonly=True)
    difference_qty = fields.Float(
        "Difference",
        compute="_compute_difference",
        help="Indicates the gap between the product's theoretical quantity and its newest quantity.",
        readonly=True,
        digits="Product Unit of Measure",
        search="_search_difference_qty",
    )
    inventory_date = fields.Datetime(
        "Inventory Date",
        readonly=True,
        default=fields.Datetime.now,
        help="Last date at which the On Hand Quantity has been computed.",
    )
    outdated = fields.Boolean(
        string="Quantity outdated",
        compute="_compute_outdated",
        search="_search_outdated",
    )
    product_tracking = fields.Selection(string="Tracking", related="product_id.tracking", readonly=True)
    quant_id = fields.Many2one("stock.quant")
    hide_theoretical = fields.Boolean(compute="_compute_hide_theoretical")

    @api.depends("inventory_id.blind_count", "inventory_id.state")
    @api.depends_context("uid")
    def _compute_hide_theoretical(self):
        for line in self:
            line.hide_theoretical = line.inventory_id.hide_theoretical

    @api.depends("product_qty", "theoretical_qty")
    def _compute_difference(self):
        for line in self:
            line.difference_qty = line.product_qty - line.theoretical_qty

    @api.depends(
        "inventory_date",
        "product_id.stock_move_ids",
        "theoretical_qty",
        "product_uom_id",
    )
    def _compute_outdated(self):
        # Build a mapping per inventory: {(product_id, location_id, lot_id, package_id, owner_id): qty}
        grouped_by_inventory = {}
        for inventory in self.inventory_id:
            groups = inventory._get_quantities()
            mapping = {}
            for product, location, lot, package, owner, quantity in groups:
                key = (product.id, location.id, lot.id, package.id, owner.id)
                mapping[key] = quantity
            grouped_by_inventory[inventory] = mapping
        for line in self:
            mapping = grouped_by_inventory.get(line.inventory_id, {})
            if line.state == "done" or not line.id:
                line.outdated = False
                continue
            qty = mapping.get(
                (
                    line.product_id.id,
                    line.location_id.id,
                    line.prod_lot_id.id,
                    line.package_id.id,
                    line.partner_id.id,
                ),
                0,
            )
            if line.product_uom_id.compare(qty, line.theoretical_qty) != 0:
                line.outdated = True
            else:
                line.outdated = False

    def _compute_is_editable(self):
        for line in self:
            if line.inventory_id.state != "confirm":
                line.is_editable = False
            else:
                line.is_editable = True

    def _compute_is_price_editable(self):
        config_parameter = self.env["ir.config_parameter"].sudo()
        use_inventory_price = config_parameter.get_str(key="stock.use_inventory_price", default="True")
        use_inventory_price = safe_eval(use_inventory_price)
        for line in self:
            if not use_inventory_price:
                line.is_price_editable = False
            else:
                line.is_price_editable = True

    @api.onchange(
        "product_id",
        "location_id",
        "product_uom_id",
        "prod_lot_id",
        "partner_id",
        "package_id",
    )
    def _onchange_quantity_context(self):
        if self.product_id:
            self.product_uom_id = self.product_id.uom_id
        if self.product_id and self.location_id:  # TDE FIXME: last part added because crash
            theoretical_qty = self.product_id.get_theoretical_quantity(
                self.product_id.id,
                self.location_id.id,
                lot_id=self.prod_lot_id.id,
                package_id=self.package_id.id,
                owner_id=self.partner_id.id,
                to_uom=self.product_uom_id.id,
            )
        else:
            theoretical_qty = 0
        # Sanity check on the lot.
        if self.prod_lot_id:
            if not self.product_id.tracking or self.product_id != self.prod_lot_id.product_id:
                self.prod_lot_id = False

        if self.prod_lot_id and self.product_id.tracking == "serial":
            # We force `product_qty` to 1 for SN tracked product because it's
            # the only relevant value aside 0 for this kind of product.
            self.product_qty = 1
        elif (
            self.product_id
            and not self.inventory_id.blind_count
            and self.product_uom_id.compare(self.product_qty, self.theoretical_qty) == 0
        ):
            # We update `product_qty` only if it equals to `theoretical_qty` to
            # avoid to reset quantity when user manually set it.
            self.product_qty = theoretical_qty
        self.theoretical_qty = theoretical_qty

    @api.model_create_multi
    def create(self, vals_list):
        """Override to handle the case we create inventory line without
        `theoretical_qty` because this field is usually computed, but in some
        case (typicaly in tests), we create inventory line without trigger the
        onchange, so in this case, we set `theoretical_qty` depending of the
        product's theoretical quantity.
        Handles the same problem with `product_uom_id` as this field is normally
        set in an onchange of `product_id`.
        Finally, this override checks we don't try to create a duplicated line.
        """
        products = self.env["product.product"].browse([vals.get("product_id") for vals in vals_list])
        for product, values in zip(products, vals_list, strict=False):
            if "theoretical_qty" not in values:
                theoretical_qty = self.env["product.product"].get_theoretical_quantity(
                    values["product_id"],
                    values["location_id"],
                    lot_id=values.get("prod_lot_id"),
                    package_id=values.get("package_id"),
                    owner_id=values.get("partner_id"),
                    to_uom=values.get("product_uom_id"),
                )
                values["theoretical_qty"] = theoretical_qty
            if "product_id" in values and "product_uom_id" not in values:
                if product:
                    values["product_uom_id"] = product.product_tmpl_id.uom_id.id
                else:
                    if self.env.context.get("default_product_id", False):
                        product = self.env["product.product"].browse(self.env.context.get("default_product_id", False))
                        values["product_uom_id"] = product.product_tmpl_id.uom_id.id
        res = super().create(vals_list)
        res._check_count_not_finished()
        res._check_no_duplicate_line()
        return res

    def _check_count_not_finished(self):
        finished = self.inventory_id.filtered(lambda inventory: inventory.state == "counted")
        if finished:
            raise UserError(
                self.env._(
                    "The count of the inventory '%s' is finished. Resume the count to change its lines.",
                    finished[0].name,
                )
            )

    @api.ondelete(at_uninstall=False)
    def _unlink_except_count_finished(self):
        self._check_count_not_finished()

    def write(self, vals):
        if COUNT_FIELDS & vals.keys():
            self._check_count_not_finished()
        res = super().write(vals)
        if "inventory_id" in vals:
            self._check_count_not_finished()
        if "product_qty" in vals:
            for line in self:
                quants = line.get_quants()
                if len(quants) == 1:
                    if quants.inventory_quantity != line.product_qty:
                        quants.write({"inventory_quantity": line.product_qty})
        self._check_no_duplicate_line()
        return res

    def _check_no_duplicate_line(self):
        domain = [
            ("product_id", "in", self.product_id.ids),
            ("location_id", "in", self.location_id.ids),
            "|",
            ("partner_id", "in", self.partner_id.ids),
            ("partner_id", "=", None),
            "|",
            ("package_id", "in", self.package_id.ids),
            ("package_id", "=", None),
            "|",
            ("prod_lot_id", "in", self.prod_lot_id.ids),
            ("prod_lot_id", "=", None),
            "|",
            ("inventory_id", "in", self.inventory_id.ids),
            ("inventory_id", "=", None),
        ]
        groupby_fields = [
            "product_id",
            "location_id",
            "partner_id",
            "package_id",
            "prod_lot_id",
            "inventory_id",
        ]
        lines_count = {}
        for group in self._read_group(domain, groupby=groupby_fields, aggregates=("__count",)):
            key = group[:6]
            lines_count[key] = group[6]
        for line in self:
            key = (
                line.product_id,
                line.location_id,
                line.partner_id,
                line.package_id,
                line.prod_lot_id,
                line.inventory_id,
            )
            if lines_count.get(key, 0) > 1:
                raise UserError(
                    self.env._(
                        "There is already one inventory adjustment line for this product,"
                        " you should rather modify this one instead of creating a new one."
                    )
                )

    @api.constrains("product_id")
    def _check_product_id(self):
        """As no quants are created for consumable products, it should not be possible do adjust
        their quantity.
        """
        for line in self:
            if not line.product_id.is_storable:
                raise ValidationError(
                    self.env._("You can only adjust storable products.")
                    + f"\n\n{line.product_id.display_name} -> {line.product_id.type}"
                )

    def _get_move_values(self, qty, location_id, location_dest_id, out):
        self.ensure_one()
        return {
            # "name": self.env._("INV:") + (self.inventory_id.name or ""),
            "product_id": self.product_id.id,
            "uom_id": self.product_uom_id.id,
            "product_uom_qty": qty,
            "date": self.inventory_id.date,
            "company_id": self.inventory_id.company_id.id,
            "inventory_id": self.inventory_id.id,
            "state": "confirmed",
            "restrict_partner_id": self.partner_id.id,
            "location_id": location_id,
            "location_dest_id": location_dest_id,
            "is_inventory": True,
            # referinta miscarii (si a notei contabile) = numele documentului de inventar
            "inventory_name": self.inventory_id.name,
            "move_line_ids": [
                (
                    0,
                    0,
                    {
                        "product_id": self.product_id.id,
                        "lot_id": self.prod_lot_id.id,
                        # "product_uom_qty": 0,  # bypass reservation here
                        "uom_id": self.product_uom_id.id,
                        "quantity": qty,
                        "package_id": out and self.package_id.id or False,
                        "result_package_id": (not out) and self.package_id.id or False,
                        "location_id": location_id,
                        "location_dest_id": location_dest_id,
                        "owner_id": self.partner_id.id,
                        "picked": True,
                    },
                )
            ],
        }

    def _get_virtual_location(self):
        return self.product_id.with_company(self.company_id).property_stock_inventory

    def _generate_moves(self):
        vals_list = []
        for line in self:
            virtual_location = line._get_virtual_location()
            if line.product_id.uom_id.is_zero(line.difference_qty):
                continue
            if line.difference_qty > 0:  # found more than expected
                vals = line._get_move_values(line.difference_qty, virtual_location.id, line.location_id.id, False)
            else:
                vals = line._get_move_values(
                    abs(line.difference_qty),
                    line.location_id.id,
                    virtual_location.id,
                    True,
                )
            vals_list.append(vals)
        return self.env["stock.move"].create(vals_list)

    def get_quants(self, create=False):
        all_quants = self.env["stock.quant"]
        for line in self:
            quants = self.env["stock.quant"]._gather(
                line.product_id,
                line.location_id,
                lot_id=line.prod_lot_id,
                package_id=line.package_id,
                owner_id=line.partner_id,
                strict=True,
            )
            if not quants and create:
                quants = self.env["stock.quant"].create(
                    {
                        "product_id": line.product_id.id,
                        "lot_id": line.prod_lot_id.id,
                        "owner_id": line.partner_id.id,
                        "location_id": line.location_id.id,
                        "package_id": line.package_id.id,
                    }
                )
            all_quants |= quants
        return all_quants

    def action_refresh_quantity(self):
        filtered_lines = self.filtered(lambda li: li.state != "done")
        for line in filtered_lines:
            if line.outdated:
                quants = line.get_quants()
                if quants.exists():
                    quantity = sum(quants.mapped("quantity"))
                    if line.theoretical_qty != quantity:
                        line.theoretical_qty = quantity
                else:
                    line.theoretical_qty = 0
                line.inventory_date = fields.Datetime.now()

    def action_reset_product_qty(self):
        """Write `product_qty` to zero on the selected records."""
        impacted_lines = self.env["stock.inventory.line"]
        for line in self:
            if line.state == "done":
                continue
            impacted_lines |= line
        impacted_lines.write({"product_qty": 0})

    def _search_difference_qty(self, operator, value):
        """Compare the difference of the lines of the active inventory with the requested value.

        The difference is not stored, so it is compared in Python, with the rounding of the
        product unit (``value`` False/None means zero).
        """
        if not self.env.context.get("default_inventory_id"):
            raise NotImplementedError(
                self.env._(
                    "Unsupported search on %s outside of an Inventory Adjustment",
                    "difference_qty",
                )
            )
        if operator in ("=", "!="):
            operator, value = ("in" if operator == "=" else "not in"), [value]
        checks = {
            "in": lambda cmps: any(c == 0 for c in cmps),
            "not in": lambda cmps: all(c != 0 for c in cmps),
            "<": lambda cmps: cmps[0] < 0,
            "<=": lambda cmps: cmps[0] <= 0,
            ">": lambda cmps: cmps[0] > 0,
            ">=": lambda cmps: cmps[0] >= 0,
        }
        if operator not in checks:
            raise NotImplementedError()
        values = [float(v or 0.0) for v in (value if operator in ("in", "not in") else [value])]
        inventory_id = self.env.context.get("default_inventory_id")
        if self.env["stock.inventory"].browse(inventory_id).hide_theoretical:
            raise UserError(self.env._("The differences are hidden until the count is finished."))
        lines = self.search([("inventory_id", "=", inventory_id)])
        line_ids = lines.filtered(
            lambda line: checks[operator]([line.product_id.uom_id.compare(line.difference_qty, v) for v in values])
        ).ids
        return [("id", "in", line_ids)]

    def _search_outdated(self, operator, value):
        if operator != "=":
            if operator == "!=" and isinstance(value, bool):
                value = not value
            else:
                raise NotImplementedError()
        if not self.env.context.get("default_inventory_id"):
            raise NotImplementedError(
                self.env._(
                    "Unsupported search on %s outside of an Inventory Adjustment",
                    "outdated",
                )
            )
        lines = self.search([("inventory_id", "=", self.env.context.get("default_inventory_id"))])
        line_ids = lines.filtered(lambda line: line.outdated == value).ids
        return [("id", "in", line_ids)]

    def create_inventory_out_move(self, svl_qty):
        """
        Creates a move from line location to inventory location
        :param svl_qty: quantity to move
        :return: created move
        """
        # svl_total_value, svl_total_quantity = self.get_old_svl_value()
        values = {
            "company_id": self.company_id.id,
            "date": self.inventory_id.date,
            "location_dest_id": self.product_id.property_stock_inventory.id,
            "location_id": self.location_id.id,
            "procure_method": "make_to_stock",
            "product_id": self.product_id.id,
            "uom_id": self.product_id.uom_id.id,
            "product_uom_qty": self.theoretical_qty,
            "state": "done",
        }
        move = self.env["stock.move"].create(values)
        return move

    def create_inventory_in_move(self):
        """
        Creates a move from inventory location to line location. Theoretical quantity is used, because a new move
        will be created by the inventory line (if quantities are different)
        :return: created move
        """
        # svl_total_value, svl_total_quantity = self.get_old_svl_value()
        values = {
            "company_id": self.company_id.id,
            "date": self.inventory_id.date,
            "location_dest_id": self.location_id.id,
            "location_id": self.product_id.property_stock_inventory.id,
            "procure_method": "make_to_stock",
            "product_id": self.product_id.id,
            "uom_id": self.product_id.uom_id.id,
            "product_uom_qty": self.theoretical_qty,
            "state": "done",
        }
        move = self.env["stock.move"].create(values)
        return move
