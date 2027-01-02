# © 2027 Terrabit
# See README.rst file on addons root folder for license details

import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from ..color_scale import color_scale

MODULE = "deltatech_backend_theme"


class ResCompany(models.Model):
    _inherit = "res.company"

    backend_palette = fields.Selection(
        [
            ("standard", "Odoo Standard"),
            ("midnight", "Midnight Blue"),
            ("rosewood", "Rosewood"),
            ("sage", "Sage & Sand"),
            ("mocha", "Mocha Earth"),
            ("logo", "Company Logo"),
        ],
        default="standard",
        required=True,
        help="Colors of the backend when this is the main active company.",
    )
    backend_palette_color = fields.Char(
        string="Starting Color",
        help="The palette is generated from this color. It is taken from the logo, but you can change it.",
    )

    @api.constrains("backend_palette", "backend_palette_color")
    def _check_backend_palette_color(self):
        for company in self:
            color = company.backend_palette_color
            if color and not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                raise ValidationError(self.env._("The starting color must look like #1A2B3C."))

    @api.model_create_multi
    def create(self, vals_list):
        companies = super().create(vals_list)
        companies.filtered(lambda c: c.backend_palette == "logo")._update_backend_theme()
        return companies

    def write(self, vals):
        res = super().write(vals)
        if "backend_palette" in vals or "backend_palette_color" in vals:
            self._update_backend_theme()
        return res

    def unlink(self):
        self._unlink_backend_theme()
        return super().unlink()

    def _get_backend_logo_colors(self):
        """Main and second color of the logo, or False when it has none."""
        self.ensure_one()
        logo = self.with_context(bin_size=False).logo
        return self.env["base.document.layout"].extract_image_primary_secondary_colors(logo)

    def _get_backend_theme_bundle(self, color_scheme):
        """Asset bundle of the company palette, or False for the standard colors."""
        self.ensure_one()
        palette = self.backend_palette
        if not palette or palette == "standard":
            return False
        if palette == "logo":
            palette = f"company_{self.id}"
        return f"{MODULE}.{palette}_{'dark' if color_scheme == 'dark' else 'light'}"

    def _update_backend_theme(self):
        """Store the logo palette as an SCSS attachment, read by one light and one dark bundle."""
        self._unlink_backend_theme()
        for company in self.filtered(lambda c: c.backend_palette == "logo"):
            if not company.backend_palette_color:
                color = company._get_backend_logo_colors()[0]
                if not color:
                    raise ValidationError(
                        self.env._(
                            "No color can be read from the logo of %s. Upload a PNG or JPG logo, or choose a starting color.",
                            company.display_name,
                        )
                    )
                # The write calls this method again, now with a color.
                company.backend_palette_color = color
                continue
            colors = color_scale(company.backend_palette_color)
            # The color is part of the address: another color always gives another stylesheet address.
            color = company.backend_palette_color.lower()
            url = f"/_custom/{MODULE}/company_{company.id}_{color[1:]}.scss"
            self.env["ir.attachment"].sudo().create(
                {
                    "name": url,
                    "url": url,
                    "type": "binary",
                    "mimetype": "text/scss",
                    "raw": "".join(f"$dbt-color-{i}: {c};\n" for i, c in enumerate(colors, 1)).encode(),
                }
            )
            vals_list = []
            for mode in ("light", "dark"):
                bundle = f"{MODULE}.company_{company.id}_{mode}"
                vals_list += [
                    {
                        "name": bundle,
                        "bundle": bundle,
                        "directive": "include",
                        "path": f"{MODULE}.base_{mode}",
                        "sequence": 1,
                    },
                    {"name": bundle, "bundle": bundle, "directive": "prepend", "path": url, "sequence": 2},
                ]
            self.env["ir.asset"].sudo().create(vals_list)

    def _unlink_backend_theme(self):
        for company_id in self.ids:
            self.env["ir.attachment"].sudo().search(
                [("url", "=like", f"/_custom/{MODULE}/company\\_{company_id}\\_%.scss")]
            ).unlink()
            bundles = [f"{MODULE}.company_{company_id}_{mode}" for mode in ("light", "dark")]
            self.env["ir.asset"].sudo().search([("bundle", "in", bundles)]).unlink()
