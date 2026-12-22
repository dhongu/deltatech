# ©  2025 Terrabit
#              Voicu Stefan <stefan(@)terrabit(.)ro
# See README.rst file on addons root folder for license details

from markupsafe import Markup, escape

from odoo import api, fields, models
from odoo.tools.mail import is_html_empty

# nivel -> culoarea semaforului; aceleași nuanțe ca decorațiile din lista de produse
# (danger, warning, info, success), ca nivelul să aibă aceeași culoare peste tot
LEVEL_COLORS = {
    "hidden": "#E24B4A",
    "weak": "#EF9F27",
    "good": "#1A8A9C",
    "optimal": "#3B8526",
}


class ProductTemplate(models.Model):
    _inherit = "product.template"

    website_visibility_score = fields.Integer(
        string="Visibility Score",
        compute="_compute_website_visibility",
        store=True,
        help="Score 0-100: how complete and optimized the product is for the website catalog.",
    )
    website_visibility_level = fields.Selection(
        selection=[
            ("hidden", "Invisible"),
            ("weak", "Weak"),
            ("good", "Good"),
            ("optimal", "Optimal"),
        ],
        string="Visibility Level",
        compute="_compute_website_visibility",
        store=True,
    )
    website_visibility_badge = fields.Html(
        string="Visibility",
        compute="_compute_website_visibility_html",
        sanitize=False,
    )
    website_visibility_detail = fields.Html(
        string="Visibility Breakdown",
        compute="_compute_website_visibility_html",
        sanitize=False,
    )

    # -- criterii ------------------------------------------------------------

    def _get_visibility_checks(self):
        """Întoarce {cod_criteriu: bool} - dacă produsul îndeplinește criteriul."""
        self.ensure_one()
        return {
            "seo": bool(self.is_seo_optimized),
            "main_image": bool(self.image_1920),
            "website_description": not is_html_empty(self.website_description),
            "public_category": bool(self.public_categ_ids),
            "gallery": len(self.product_template_image_ids) >= 2,
            "ecommerce_description": not is_html_empty(self.description_ecommerce),
            "sale_price": self.list_price > 0,
            # la produsele cu variante, referința internă stă pe variante (pe șablon e goală);
            # doar variantele active, ca scorul să nu depindă de contextul active_test
            "default_code": bool(self.default_code)
            or any(self.product_variant_ids.filtered("active").mapped("default_code")),
        }

    def _get_active_visibility_criteria(self):
        """Doar criteriile active, oricare ar fi contextul (recalcularea rulează cu active_test=False)."""
        return self.env["deltatech.product.visibility.criterion"].with_context(active_test=True).search([])

    @staticmethod
    def _visibility_level_for_score(score):
        if score >= 90:
            return "optimal"
        if score >= 70:
            return "good"
        if score >= 40:
            return "weak"
        return "hidden"

    # -- scor ----------------------------------------------------------------

    @api.depends(
        "is_seo_optimized",
        "image_1920",
        "website_description",
        "public_categ_ids",
        "product_template_image_ids",
        "description_ecommerce",
        "list_price",
        "default_code",
        "product_variant_ids.default_code",
        "product_variant_ids.active",
    )
    def _compute_website_visibility(self):
        criteria = self._get_active_visibility_criteria()
        weights = {c.code: max(c.weight, 0) for c in criteria}
        total_weight = sum(weights.values())
        for product in self:
            checks = product._get_visibility_checks()
            earned = sum(weights.get(code, 0) for code, met in checks.items() if met)
            # normalizat la 0-100 (robust dacă ponderile nu însumează exact 100)
            score = round(earned * 100 / total_weight) if total_weight else 0
            product.website_visibility_score = score
            product.website_visibility_level = self._visibility_level_for_score(score)

    # -- reprezentare vizuală (semafor + defalcare) --------------------------

    @api.depends(
        "website_visibility_score",
        "website_visibility_level",
        "is_published",
        "is_seo_optimized",
        "image_1920",
        "website_description",
        "public_categ_ids",
        "product_template_image_ids",
        "description_ecommerce",
        "list_price",
        "default_code",
        "product_variant_ids.default_code",
        "product_variant_ids.active",
    )
    def _compute_website_visibility_html(self):
        criteria = self._get_active_visibility_criteria()
        for product in self:
            product.website_visibility_badge = product._render_visibility_badge()
            product.website_visibility_detail = product._render_visibility_detail(criteria)

    def _render_visibility_badge(self):
        self.ensure_one()
        level = self.website_visibility_level or "hidden"
        color = LEVEL_COLORS[level]
        label = dict(self._fields["website_visibility_level"]._description_selection(self.env))[level]
        score = self.website_visibility_score
        if self.is_published:
            pub_color, pub_text = "#0F6E56", self.env._("Published")
        else:
            pub_color, pub_text = "#888780", self.env._("Unpublished")
        return Markup(
            '<div style="display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap;">'
            '<span style="display:inline-flex;align-items:center;gap:6px;padding:4px 12px;'
            'border-radius:999px;border:1px solid {color};">'
            '<span style="width:11px;height:11px;border-radius:50%;background:{color};"></span>'
            '<span style="font-weight:500;color:{color};">{score}% · {label}</span>'
            "</span>"
            '<span style="display:inline-flex;align-items:center;gap:5px;padding:3px 10px;'
            'border-radius:999px;border:1px solid {pub_color};color:{pub_color};font-size:12px;">'
            "{pub_text}</span>"
            "</div>"
        ).format(color=color, score=score, label=label, pub_color=pub_color, pub_text=pub_text)

    def _render_visibility_detail(self, criteria):
        self.ensure_one()
        checks = self._get_visibility_checks()
        missing = Markup("")
        met = Markup("")
        for crit in criteria:
            is_met = checks.get(crit.code, False)
            name = escape(crit.name)
            if is_met:
                met += Markup(
                    '<span style="display:inline-flex;align-items:center;gap:5px;font-size:12px;'
                    'color:#27500A;background:#EAF3DE;border-radius:999px;padding:4px 10px;margin:0 4px 4px 0;">'
                    "✓ {name} +{w}</span>"
                ).format(name=name, w=crit.weight)
            else:
                missing += Markup(
                    '<div style="display:flex;align-items:center;gap:10px;padding:8px 10px;'
                    'background:#FCEBEB;border-radius:8px;margin-bottom:7px;">'
                    '<span style="color:#A32D2D;font-weight:500;">✕</span>'
                    '<span style="flex:1;font-size:13px;color:#501313;">{name}</span>'
                    '<span style="font-size:13px;font-weight:500;color:#A32D2D;">0 / {w}</span>'
                    "</div>"
                ).format(name=name, w=crit.weight)

        html = Markup("")
        if missing:
            html += (
                Markup('<p style="font-weight:500;margin:0 0 8px;">{}</p>').format(
                    self.env._("What lowers the visibility")
                )
                + missing
            )
        if met:
            html += (
                Markup('<p style="font-weight:500;margin:16px 0 8px;">{}</p><div>').format(self.env._("Met"))
                + met
                + Markup("</div>")
            )
        if not html:
            html = Markup('<p style="color:#888780;">{}</p>').format(
                self.env._("There are no active visibility criteria.")
            )
        return html
