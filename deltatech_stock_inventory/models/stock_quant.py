# ©  2008-2022 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from odoo import api, fields, models
from odoo.exceptions import UserError


class StockQuant(models.Model):
    _inherit = "stock.quant"

    last_inventory_date = fields.Date(string="Last Inventory Date")

    inventory_id = fields.Many2one("stock.inventory", "Inventory")
    inventory_line_id = fields.Many2one("stock.inventory.line", "Inventory Line")
    inventory_note = fields.Char()

    @api.model
    def _get_inventory_fields_write(self):
        fields = super()._get_inventory_fields_write()
        fields += ["last_inventory_date", "inventory_note"]
        return fields

    def create_inventory_lines(self):
        inventory = False

        for quant in self:
            if not quant.inventory_id and not inventory:
                inventory = self.env["stock.inventory"].create(
                    {
                        "name": self.env.context.get("inventory_name", "/"),
                        "state": "confirm",
                    }
                )
            if not quant.inventory_id and inventory:
                quant.write({"inventory_id": inventory.id})
            if quant.inventory_id and not inventory:
                inventory = quant.inventory_id

            if quant.inventory_id != inventory:
                raise UserError(self.env._("The selected items are in different inventories"))
            if not quant.inventory_line_id:
                line_values = {
                    "inventory_id": inventory.id,
                    "product_qty": quant.inventory_quantity,
                    "theoretical_qty": quant.quantity,
                    "prod_lot_id": quant.lot_id.id,
                    "partner_id": quant.owner_id.id,
                    "product_id": quant.product_id.id,
                    "location_id": quant.location_id.id,
                    "package_id": quant.package_id.id,
                    "is_ok": False,
                }
                inventory_line = self.env["stock.inventory.line"].create(line_values)
                quant.write({"inventory_line_id": inventory_line.id})

        return inventory

    def action_clear_inventory_quantity(self):
        # Butonul "Clear" renunta la numarare: quant-ul nu mai apartine documentului de inventar,
        # altfel o aplicare ulterioara ar refolosi documentul si linia vechi. Standardul apeleaza
        # metoda si la finalul _apply_inventory; acolo legaturile raman, action_apply_inventory
        # le foloseste ca sa finalizeze documentul si le goleste singur.
        if not self.env.context.get("apply_inventory"):
            self.write({"inventory_id": False, "inventory_line_id": False})
        return super().action_clear_inventory_quantity()

    def action_apply_inventory(self, date=None):
        for quant in self:
            if (
                not self.env.user.has_group("deltatech_stock_inventory.group_view_inventory_button")
                and quant.inventory_diff_quantity
            ):
                raise UserError(self.env._("Your user cannot update product quantities"))
        # for quant in self:
        #     quant.last_inventory_date = fields.Date.today()
        #     if quant.product_id:
        #         quant.product_id.write({"is_inventory_ok": True})
        #         quant.product_id.product_tmpl_id.write({"is_inventory_ok": True})

        inventory = self.filtered(lambda q: q.inventory_quantity_set).create_inventory_lines()
        if inventory and date:
            # Data de numărare din wizard datează mișcările; documentul trebuie să o urmeze
            inventory.date = date
        res = super(StockQuant, self.with_context(apply_inventory=True)).action_apply_inventory(date)
        if isinstance(res, dict) and res.get("res_model") == "stock.inventory.conflict":
            # Standardul nu a aplicat stocul, ci cere rezolvarea conflictului. Documentul ramane
            # in lucru, cu legaturile si nota, ca wizardul sa-l finalizeze pe acesta, nu unul nou.
            return res
        for quant in self:
            quant.last_inventory_date = fields.Date.today()
            inventor_line = quant.inventory_line_id
            if inventor_line:
                inventor_line.write({"is_ok": True})

        if inventory:
            values = {"date": inventory.date, "state": "done"}
            if inventory.name in ("/", self.env._("New")):
                sequence = self.env.ref("deltatech_stock_inventory.sequence_inventory_doc")
                if sequence:
                    values["name"] = sequence.next_by_id()

            inventory.write(values)
        # Nota a fost preluata in referinta mișcării; o golim ca sa nu fie refolosita tacit
        # la o ajustare ulterioara a aceluiași quant (standardul nu o curata).
        self.write({"inventory_id": False, "inventory_line_id": False, "inventory_note": False})
        return res

    def write(self, vals):
        if (
            "inventory_quantity" in vals
            and "inventory_quantity_set" in vals
            and not self.env.context.get("inventory_mode", False)
            and not self.env.user.has_group("deltatech_stock_inventory.group_view_inventory_button")
            and self.quantity != vals["inventory_quantity"]
        ):
            raise UserError(self.env._("Your user cannot update product quantities"))
        res = super().write(vals)
        if "inventory_quantity" in vals and not self.env.context.get("apply_inventory", False):
            for quant in self:
                inventor_line = quant.inventory_line_id
                if inventor_line and inventor_line.product_qty != quant.inventory_quantity:
                    inventor_line.write({"product_qty": quant.inventory_quantity, "is_ok": True})
                # else:
                #     quant.create_inventory_lines()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get("inventory_mode", False):
            for values in vals_list:
                if "inventory_quantity" in values and not self.env.user.has_group(
                    "deltatech_stock_inventory.group_view_inventory_button"
                ):
                    raise UserError(self.env._("Your user cannot update product quantities"))
        return super().create(vals_list)

    def _get_inventory_move_values(self, qty, location_id, location_dest_id, package_id=False, package_dest_id=False):
        values = super()._get_inventory_move_values(
            qty, location_id, location_dest_id, package_id=package_id, package_dest_id=package_dest_id
        )
        values["inventory_id"] = self.inventory_id.id
        # Nota de pe linie devine referinta mișcării de stoc. In 19.0 standardul nu mai pune
        # "name" in valori, ci "inventory_name" (din contextul inventory_name), care e sursa
        # pentru stock.move.reference atunci cand is_inventory.
        if self.inventory_note:
            values["inventory_name"] = self.inventory_note
        return values

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        product_id = self.env.context.get("default_product_id")  # Default product_id retrieved from context

        if product_id:  # if there is a product in context
            product = self.env["product.product"].browse(product_id)  # get the product
            putaway_rules = self.env["stock.putaway.rule"].search(
                [("product_id", "=", product.id)]
            )  # get the first putaway rule for the product
            if putaway_rules:  # should I check if the location is already in the lines?
                defaults["location_id"] = putaway_rules[
                    0
                ].location_out_id.id  # set the location_id to the location_out_id of the putaway rule

        return defaults

    def action_confirm_inventory(self):
        inventory_values = {"state": "confirm", "line_ids": []}
        for quant in self:
            if quant.location_id.usage == "internal" and (
                not quant.last_inventory_date
                or (quant.last_inventory_date and quant.last_inventory_date < fields.Date.today())
            ):
                values = {
                    "product_id": quant.product_id.id,
                    "product_uom_id": quant.product_id.uom_id.id,
                    "location_id": quant.location_id.id,
                    "prod_lot_id": quant.lot_id.id,
                    "partner_id": quant.owner_id.id,
                    "package_id": quant.package_id.id,
                    "theoretical_qty": quant.quantity,
                    "product_qty": quant.quantity,
                    "standard_price": quant.product_id.product_tmpl_id.standard_price,
                    "is_ok": True,
                }
                inventory_values["line_ids"].append((0, 0, values))
        if inventory_values["line_ids"]:
            inventory = self.env["stock.inventory"].create(inventory_values)
            inventory.action_validate()

        for quant in self:
            quant.product_id.product_tmpl_id.message_post(
                body=self.env._(
                    "Quantity %(quant)s at location %(location)s was confirmed.",
                    quant=quant.quantity,
                    location=quant.location_id.name,
                )
            )
