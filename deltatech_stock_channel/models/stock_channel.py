# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class StockChannel(models.Model):
    _name = "stock.channel"
    _description = "Stock Channel"
    _order = "sequence, name, id"
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    line_ids = fields.One2many("stock.channel.line", "channel_id", string="Locations", copy=True)
    block_sale = fields.Boolean(
        string="Sell Only the Channel Stock",
        help="A quotation cannot be confirmed when the channel does not have enough free stock.",
    )

    @api.model
    def _get_foreign_locations(self, channel=None, location=None):
        """Locations reserved exclusively for other channels.

        :param channel: channel the stock is reserved for, if any
        :param location: source location of the transfer; an exclusive location that contains it is not
            returned, because who takes the stock directly from the shelf of a channel knows it
        """
        domain = [("exclusive", "=", True), ("channel_id.active", "=", True)]
        lines = self.env["stock.channel.line"].sudo().search(domain)
        locations = lines.location_id
        if channel:
            locations -= channel.sudo().line_ids.location_id
        if location:
            locations = locations.filtered(lambda loc: not location._child_of(loc))
        return locations

    def _get_source_locations(self, location):
        """Where the channel takes the stock from, in order, for a transfer that starts from ``location``."""
        self.ensure_one()
        result = self.env["stock.location"]
        for source in self.sudo().line_ids.location_id:
            if source._child_of(location):
                result |= source
            elif location._child_of(source):
                result |= location
        return result


class StockChannelLine(models.Model):
    _name = "stock.channel.line"
    _description = "Stock Channel Location"
    _order = "sequence, id"
    _check_company_auto = True

    channel_id = fields.Many2one("stock.channel", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="channel_id.company_id", store=True)
    sequence = fields.Integer(default=10)
    location_id = fields.Many2one(
        "stock.location",
        required=True,
        ondelete="restrict",
        check_company=True,
        domain="[('usage', 'in', ('internal', 'view')), ('company_id', 'in', (company_id, False))]",
    )
    exclusive = fields.Boolean(
        help="The other channels and the transfers without a channel do not reserve from this location.",
    )

    _location_unique = models.Constraint(
        "UNIQUE(channel_id, location_id)",
        "A location can be only once in the same channel.",
    )
