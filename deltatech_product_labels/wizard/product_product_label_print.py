# ©  2015-2020 Terrabit
# See README.rst file on addons root folder for license details

import base64
import logging

import requests
from reportlab.graphics.barcode import createBarcodeDrawing

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Domain
from odoo.tools.barcode import check_barcode_encoding

_logger = logging.getLogger(__name__)

LABELARY_URL = "https://api.labelary.com/v1/printers/{dpmm}dpmm/labels/{width}x{height}/"


class ProductProductLabel(models.TransientModel):
    _name = "product.product.label"
    _description = "product.product.label"

    layout_id = fields.Many2one(
        "ir.actions.report",
        string="Layout",
        required=True,
        default=lambda self: self._default_layout_id(),
    )
    layout_type = fields.Selection(related="layout_id.report_type")
    preview_pdf = fields.Binary(attachment=False)
    label_lines = fields.One2many("product.product.label.line", "label_id", string="Labels")
    customer_id = fields.Many2one("res.partner", string="Customer")
    warehouse_id = fields.Many2one("stock.warehouse")
    use_location = fields.Boolean("Use ptw rules")
    location_id = fields.Many2one("stock.location")
    print_only_lots = fields.Boolean("Print lots only")
    pricelist_id = fields.Many2one("product.pricelist", string="Price List")
    can_generate_lots = fields.Boolean(compute="_compute_can_generate_lots")
    auto_generate_lots = fields.Boolean()

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_ids = self.env.context.get("active_ids", [])
        model = self.env.context.get("active_model", False)
        warehouse_id = self.env.context.get("warehouse", False)
        if warehouse_id:
            res["warehouse_id"] = warehouse_id
        else:
            res["warehouse_id"] = self.env.ref("stock.warehouse0").id
        label_list = []
        product_list = {}
        if model == "product.template":
            label_list = self.get_product_template_lines(active_ids)

        if model == "product.product":
            label_list = self.get_product_lines(active_ids)

        if model == "sale.order":
            product_list = self.get_saleorder_lines(active_ids)

        if model == "stock.picking":
            label_list = self.get_picking_lines(active_ids)

        if model == "stock.lot":
            label_list = self.get_lot_lines(active_ids)

        if model == "stock.quant":
            label_list = self.get_quant_lines(active_ids)

        for item in product_list:
            label_list.append([0, 0, product_list[item]])

        res["label_lines"] = label_list
        return res

    @api.model
    def _default_layout_id(self):
        # the last layout printed by the user comes from ir.default, set in print_labels
        return self.env.ref("deltatech_product_labels.report_product_product_label_a4_3x8", raise_if_not_found=False)

    @api.depends("label_lines")
    def _compute_can_generate_lots(self):
        model = self.env.context.get("active_model", False)
        for label in self:
            if model != "stock.picking":
                label.can_generate_lots = False
            else:
                label.can_generate_lots = True
                active_ids = self.env.context.get("active_ids", [])
                pickings = self.env["stock.picking"].browse(active_ids)
                for picking in pickings:
                    picking_type = picking.picking_type_id
                    if picking_type.use_create_lots or picking_type.use_existing_lots:
                        if picking_type.code not in ["incoming", "dropship"]:
                            label.can_generate_lots = False

    @api.model
    def get_product_template_lines(self, active_ids, lots_only=False):
        label_list = []
        products = self.env["product.product"]
        product_tmpl = self.env["product.template"].browse(active_ids)
        for tmpl in product_tmpl:
            products |= tmpl.product_variant_ids
        for product in products:
            if not lots_only:
                label_list.append([0, 0, {"product_id": product.id, "quantity": 1}])
            else:
                domain = [("product_id", "=", product.id)]
                if self.warehouse_id:
                    location_id = self.warehouse_id.lot_stock_id
                    domain = Domain.AND([[("location_id", "child_of", location_id.id)], domain])
                quants = self.env["stock.quant"].search(domain)
                for quant in quants:
                    if quant.location_id.usage == "internal" and quant.lot_id:
                        label_list.append(
                            [
                                0,
                                0,
                                {
                                    "product_id": product.id,
                                    "quantity": quant.quantity,
                                    "lot": quant.lot_id.name,
                                },
                            ]
                        )
        return label_list

    @api.model
    def get_product_lines(self, active_ids, lots_only=False):
        label_list = []
        products = self.env["product.product"].browse(active_ids)
        for product in products:
            if not lots_only:
                label_list.append([0, 0, {"product_id": product.id, "quantity": 1}])
            else:
                quants = self.env["stock.quant"].search([("product_id", "=", product.id)])
                for quant in quants:
                    if quant.location_id.usage == "internal" and quant.lot_id:
                        label_list.append(
                            [
                                0,
                                0,
                                {
                                    "product_id": product.id,
                                    "quantity": quant.quantity,
                                    "lot": quant.lot_id.name,
                                },
                            ]
                        )
        return label_list

    @api.model
    def get_saleorder_lines(self, active_ids):
        sale_orders = self.env["sale.order"].browse(active_ids)
        product_list = {}
        products = self.env["product.product"]
        for sale_order in sale_orders:
            for line in sale_order.order_line:
                products |= line.product_id
                if line.product_id.id not in product_list:
                    product_list[line.product_id.id] = {
                        "product_id": line.product_id.id,
                        "quantity": line.product_uom_qty,
                    }
                else:
                    product_list[line.product_id.id]["quantity"] += line.product_uom_qty
        return product_list

    @api.model
    def get_picking_lines(self, active_ids):
        pickings = self.env["stock.picking"].browse(active_ids)
        product_list = []
        for picking in pickings:
            for line in picking.move_line_ids:
                product_list.append(
                    [
                        0,
                        0,
                        {
                            "product_id": line.product_id.id,
                            "quantity": line.quantity,
                            "lot": line.lot_id.name or line.lot_name or "",
                        },
                    ]
                )
        return product_list

    @api.model
    def get_lot_lines(self, active_ids):
        lots = self.env["stock.lot"].browse(active_ids)
        product_list = []
        for lot in lots:
            product_list.append(
                [
                    0,
                    0,
                    {
                        "product_id": lot.product_id.id,
                        "quantity": lot.product_qty or 1,
                        "lot": lot.name,
                    },
                ]
            )
        return product_list

    @api.model
    def get_quant_lines(self, active_ids):
        quants = self.env["stock.quant"].browse(active_ids)
        product_list = []
        for quant in quants:
            product_list.append(
                [
                    0,
                    0,
                    {
                        "product_id": quant.product_id.id,
                        "quantity": quant.quantity or 1,
                        "lot": quant.lot_id.name if quant.lot_id else "",
                    },
                ]
            )
        return product_list

    def generate_lots(self):
        active_ids = self.env.context.get("active_ids", [])
        pickings = self.env["stock.picking"].browse(active_ids)
        for picking in pickings:
            picking_type = picking.picking_type_id
            if picking_type.use_create_lots or picking_type.use_existing_lots:
                if picking_type.code in ["incoming", "dropship"]:
                    for line in picking.move_line_ids:
                        if line.product_id.tracking == "lot" and not line.lot_name:
                            line.lot_name = self.env["ir.sequence"].next_by_code("stock.lot.serial")
        self.label_lines.unlink()
        label_list = self.get_picking_lines(active_ids)
        for label in label_list:
            label[2]["label_id"] = self.id
            self.label_lines.create(label[2])

    def _get_print_lines(self):
        """The label lines repeated by their quantity, one item for each label to print"""
        return [line for label in self for line in label.label_lines for _i in range(int(line.quantity))]

    def print_labels(self):
        if self.auto_generate_lots:
            self.generate_lots()
        # the next wizard of this user proposes the same layout
        self.env["ir.default"].sudo().set(self._name, "layout_id", self.layout_id.id, user_id=self.env.uid)
        report = self.layout_id.report_action(self)
        return report

    def action_preview_zpl(self):
        """Converts the ZPL labels to PDF with the Labelary service, as the AWB preview does"""
        self.ensure_one()
        report = self.layout_id
        if report.report_type != "qweb-text":
            raise UserError(self.env._("The preview is available only for the ZPL (text) layouts."))
        if self.auto_generate_lots:
            self.generate_lots()
        zpl, _format = report._render_qweb_text(report.report_name, self.ids)
        width, height, dpmm = report._get_zpl_label_size()
        url = LABELARY_URL.format(dpmm=dpmm, width=round(width / 25.4, 2), height=round(height / 25.4, 2))
        try:
            response = requests.post(url, headers={"Accept": "application/pdf"}, files={"file": zpl}, timeout=20)
        except requests.RequestException as e:
            _logger.warning("Labelary request failed: %s", e)
            raise UserError(self.env._("The label preview service is not available: %s", e)) from e
        if response.status_code != 200:
            raise UserError(self.env._("The label preview failed: %s", response.text))
        self.preview_pdf = response.content
        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content?model={self._name}&id={self.id}&field=preview_pdf"
            "&filename=labels_preview.pdf&download=false",
            "target": "new",
        }

    @api.onchange("print_only_lots")
    def onchange_lots_option(self):
        if self.print_only_lots:
            self.label_lines.write({"label_id": False})
            self.label_lines.unlink()
            active_ids = self.env.context.get("active_ids", [])
            model = self.env.context.get("active_model", False)
            if model == "product.template":
                label_list = self.get_product_template_lines(active_ids, True)
                vals = []
                for label in label_list:
                    vals.append(
                        {
                            "product_id": label[2]["product_id"],
                            "quantity": label[2]["quantity"],
                            "lot": label[2]["lot"],
                        }
                    )
                lines = self.env["product.product.label.line"].create(vals)
                self.write({"label_lines": [(4, line_id) for line_id in lines.ids]})
            if model == "product.product":
                label_list = self.get_product_lines(active_ids, True)
                vals = []
                for label in label_list:
                    vals.append(
                        {
                            "product_id": label[2]["product_id"],
                            "quantity": 1,
                            "lot": label[2]["lot"],
                        }
                    )
                lines = self.env["product.product.label.line"].create(vals)
                self.write({"label_lines": [(4, line_id) for line_id in lines.ids]})
            if model == "sale.order":
                return False

            if model == "stock.picking":
                return False

    @api.onchange("pricelist_id")
    def onchange_pricelist(self):
        for label in self:
            label.label_lines._compute_price()


class ProductProductLabelLine(models.TransientModel):
    _name = "product.product.label.line"
    _description = "product.product.label.line"

    label_id = fields.Many2one(comodel_name="product.product.label", string="Product Label")
    product_id = fields.Many2one(comodel_name="product.product", string="Product")
    quantity = fields.Integer(string="Label Qty", default=1)

    barcode_image = fields.Binary(string="Barcode Image", compute="_compute_barcode_image")

    lot = fields.Char()
    price = fields.Float(compute="_compute_price")
    price_incl = fields.Float("Price incl. Taxes", compute="_compute_price_incl", digits="Product Price")
    currency_id = fields.Many2one("res.currency", compute="_compute_price_incl")
    unit_price_incl = fields.Float("Unit Price incl. Taxes", compute="_compute_unit_price_incl", digits="Product Price")
    unit_price_uom_id = fields.Many2one("uom.uom", compute="_compute_unit_price_incl")
    deposit = fields.Float("Deposit", compute="_compute_deposit", digits="Product Price")

    def _compute_barcode_image(self):
        for line in self:
            line.barcode_image = False
            barcode = line.product_id.barcode
            if barcode and check_barcode_encoding(barcode, "ean13"):
                barcode_image = createBarcodeDrawing(
                    "EAN13",
                    value=barcode,
                    width=200,
                    height=100,
                    humanReadable=True,
                )
            elif barcode:
                # EAN-13 keeps only the first 12 digits and recomputes the check digit, so an
                # internal code with a wrong one (or of another length) would print as a
                # different code, possibly another product's. Code128 prints it as it is.
                barcode_image = createBarcodeDrawing(
                    "Code128",
                    value=barcode,
                    width=600,
                    height=100,
                    humanReadable=True,
                )
            elif line.product_id.default_code:
                barcode_image = createBarcodeDrawing(
                    "Code128",
                    value=line.product_id.default_code,
                    width=600,
                    height=100,
                    humanReadable=False,
                )
            else:
                continue
            # base64 of the SVG only; the report builds the data URI with image_data_uri
            svg = barcode_image.asString("svg")
            if isinstance(svg, str):
                svg = svg.encode()
            line.barcode_image = base64.b64encode(svg)

    def get_label_data(self):
        return {
            "label_id": self.label_id.id,
            "name": self.product_id.name,
            "code": self.product_id.default_code or False,
            "barcode": self.product_id.barcode or False,
            "lot": self.lot or False,
        }

    def get_location_line(self):
        self.ensure_one()
        self = self.sudo()
        location_line = False
        if self.label_id.warehouse_id and hasattr(self.product_id, "warehouse_loc_ids"):
            location_lines = self.product_id.warehouse_loc_ids.filtered(
                lambda p: p.warehouse_id == self.label_id.warehouse_id
            )
            if location_lines:
                location_line = location_lines[0]
        return location_line

    @api.depends("product_id", "label_id.pricelist_id")
    def _compute_price(self):
        for label_line in self:
            if not label_line.product_id:
                label_line.price = 0.0
            elif label_line.label_id.pricelist_id:
                # compute price based on pricelist
                label_line.price = label_line.label_id.pricelist_id._get_product_price(
                    label_line.product_id, quantity=1
                )
            else:
                label_line.price = label_line.product_id.lst_price

    @api.depends("price", "product_id", "label_id.pricelist_id")
    def _compute_price_incl(self):
        # the price displayed to the customer includes the taxes (VAT)
        company = self.env.company
        for line in self:
            product = line.product_id
            currency = line.label_id.pricelist_id.currency_id or product.currency_id or company.currency_id
            taxes = product.taxes_id.filtered(lambda t, c=company: t.company_id in c.parent_ids)
            line.currency_id = currency
            line.price_incl = taxes.compute_all(line.price, currency, product=product)["total_included"]

    @api.depends("price_incl", "product_id")
    def _compute_unit_price_incl(self):
        # price per unit of measure (kg, l, m...), shown next to the selling price (Directive 98/6/EC, art. 3);
        # not printed when it equals the selling price
        for line in self:
            line.unit_price_incl = 0.0
            line.unit_price_uom_id = False
            tmpl = line.product_id.product_tmpl_id
            ref_uom = tmpl.label_unit_price_uom_id
            if not ref_uom or not line.price_incl or tmpl.label_net_content <= 0 or not tmpl.label_net_content_uom_id:
                continue
            if not tmpl.label_net_content_uom_id._has_common_reference(ref_uom):
                continue
            content = tmpl.label_net_content_uom_id._compute_quantity(tmpl.label_net_content, ref_uom, round=False)
            if not content or abs(content - 1.0) < 1e-9:
                continue
            line.unit_price_incl = line.price_incl / content
            line.unit_price_uom_id = ref_uom

    def _get_label_deposit(self):
        """Hook: returning guarantee (for example the Romanian SGR) of the product, printed apart from
        the price. Bridge modules override it; the base module has no deposit."""
        self.ensure_one()
        return 0.0

    @api.depends("product_id")
    def _compute_deposit(self):
        for line in self:
            line.deposit = line._get_label_deposit()

    def get_barcode_url(self, code_format="Code128", barcode="", width=200, height=60, humanreadable=1, quiet=0):
        self.ensure_one()
        if self.product_id:
            base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
            # url = "{}/report/barcode/{}/{}".format(base_url, format, barcode)
            url = f"{base_url}/report/barcode/?barcode_type={code_format}&value={barcode}&width={width}&height={height}&humanreadable={humanreadable}&quiet={quiet}"

            return url
        else:
            return False
