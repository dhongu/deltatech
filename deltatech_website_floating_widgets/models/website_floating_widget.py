# © 2024 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class WebsiteFloatingWidget(models.Model):
    _name = "website.floating.widget"
    _description = "Website Floating Widget"
    _order = "sequence"

    name = fields.Char(string="Name", required=True)
    # Odoo 20 dropped Font Awesome: the keys are Material Symbols names or
    # brand icons of the Odoo UI font (``oi_*``), rendered as
    # ``<i class="oi" data-icon="..."/>``.
    icon = fields.Selection(
        [
            ("phone", "Phone"),
            ("mail", "Email"),
            ("oi_whatsapp", "WhatsApp"),
            ("oi_facebook", "Facebook"),
            ("oi_instagram", "Instagram"),
            ("oi_x", "X (Twitter)"),
            ("oi_linkedin", "LinkedIn"),
            ("oi_tiktok", "TikTok"),
            ("info", "Info"),
            ("question_mark", "Question"),
            ("priority_high", "Exclamation"),
            ("location_on", "Map Marker"),
            ("public", "Globe"),
            ("chat_bubble", "Comment"),
            ("forum", "Comments"),
            ("person", "User"),
            ("search", "Search"),
            ("open_in_new", "External Link"),
            ("alternate_email", "At"),
            ("link", "Link"),
            ("share", "Share"),
        ],
        string="Icon",
        required=True,
        default="info",
    )
    icon_preview = fields.Html(string="Preview", compute="_compute_icon_preview", sanitize=False)
    link = fields.Char(string="Link", required=True)
    new_tab = fields.Boolean(string="Open in new tab", default=False)
    type = fields.Selection(
        [("url", "URL"), ("phone", "Phone"), ("email", "Email")], string="Type", default="url", required=True
    )
    sequence = fields.Integer(string="Sequence", default=10)
    display_on_mobile = fields.Boolean(string="Display on Mobile", default=True)
    display_on_desktop = fields.Boolean(string="Display on Desktop", default=True)
    active = fields.Boolean(string="Active", default=True)
    background_color = fields.Char(string="Background Color", default="#875A7B")
    text_color = fields.Char(string="Text Color", default="#FFFFFF")
    button_shape = fields.Selection(
        [
            ("circle", "Circle"),
            ("square", "Square"),
            ("rounded", "Rounded"),
        ],
        string="Button Shape",
        default="circle",
        required=True,
    )

    def get_link(self):
        self.ensure_one()
        if self.type == "phone":
            return f"tel:{self.link}"
        if self.type == "email":
            return f"mailto:{self.link}"
        return self.link

    @api.depends("icon")
    def _compute_icon_preview(self):
        for record in self:
            if record.icon:
                record.icon_preview = f'<i class="oi" data-icon="{record.icon}" style="--oi-font-size: 24px;"></i>'
            else:
                record.icon_preview = False
