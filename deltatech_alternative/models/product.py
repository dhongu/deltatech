# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

import logging
import re

from odoo import api, fields, models
from odoo.fields import Domain
from odoo.tools import formatLang, str2bool
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)

# Only explicit delimiters separate two codes. Whitespace must NOT be treated as
# a delimiter: many OEM part numbers contain spaces ("366 200 05 01"), and
# splitting on them destroys the code and makes the product unsearchable.
_CODE_SEPARATOR_RE = re.compile(r"[;,]+")


def _int_param(get_param, key, default):
    """Integer system parameter; ``default`` when missing or not a number."""
    try:
        return int(get_param(key, default))
    except (TypeError, ValueError):
        return default


def _name_search_alternative(model, res, name, domain, operator, limit, code_path):
    """Append to ``res`` the records of ``model`` whose alternative code matches ``name``.

    The caller's domain (sale_ok, category, company...) and the record rules
    still apply: the alternative code is only one more condition of the search
    on ``model``, not a separate search on ``product.alternative``.

    ``alternative.length_min`` (default 3) is the minimum length of the text
    searched in the alternative codes: a shorter text cannot use the trigram
    index and would scan the whole table. ``alternative.limit`` (default 10)
    caps the number of records added by alternative code; 0 means no cap.
    """
    if not name or operator in Domain.NEGATIVE_OPERATORS:
        return res
    if limit and len(res) >= limit:
        return res
    get_param = model.env["ir.config_parameter"].sudo().get_param
    if not safe_eval(get_param("alternative.search_name", "False")):
        return res
    if len(name.strip()) < _int_param(get_param, "alternative.length_min", 3):
        return res

    left = limit - len(res) if limit else None
    alt_limit = _int_param(get_param, "alternative.limit", 10)
    if alt_limit > 0:
        left = min(left, alt_limit) if left else alt_limit
    alt_domain = Domain(domain or Domain.TRUE) & Domain(code_path, operator, name)
    if res:
        alt_domain &= Domain("id", "not in", [r[0] for r in res])
    records = model.search_fetch(alt_domain, ["display_name"], limit=left)
    return res + [(record.id, record.display_name) for record in records]


class ProductTemplate(models.Model):
    _inherit = "product.template"

    alternative_code = fields.Char(
        string="Alternative Code",
        inverse="_inverse_alternative_code",
        compute="_compute_alternative_code",
    )
    alternative_ids = fields.One2many("product.alternative", "product_tmpl_id", string="Alternatives")

    used_for = fields.Char(string="Used For")

    def _inverse_alternative_code(self):
        for product in self:
            if any(a.hide for a in product.alternative_ids):
                continue
            if len(product.alternative_ids) == 1:
                product.alternative_ids.name = product.alternative_code
            if not product.alternative_ids:
                product.alternative_ids = self.env["product.alternative"].create({"name": product.alternative_code})

    @api.depends("alternative_ids", "alternative_ids.name", "alternative_ids.hide", "alternative_ids.sequence")
    def _compute_alternative_code(self):
        for product in self:
            codes = []
            for cod in product.alternative_ids:
                if cod.name and not cod.hide:
                    codes += [cod.name]

            code = "; ".join(codes)
            product.alternative_code = code

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        res = super().name_search(name=name, domain=domain, operator=operator, limit=limit)
        return _name_search_alternative(self, res, name, domain, operator, limit, "alternative_ids.name")


class ProductProduct(models.Model):
    _inherit = "product.product"

    # def _name_search nu mai exista in 18.0

    @api.depends_context("formatted_display_name")
    def _compute_display_name(self):
        """Selection dropdown (``formatted_display_name``): optional classic name and stock.

        Odoo 19 shows ``name`` with the internal reference muted on the right. With
        *Code before name* the dropdown keeps the classic ``[code] name``; with *Show
        stock* the muted part shows the quantity on hand. Elsewhere the name is unchanged.
        """
        super()._compute_display_name()
        if not self.env.context.get("formatted_display_name"):
            return
        get_param = self.env["ir.config_parameter"].sudo().get_param
        code_first = str2bool(get_param("alternative.dropdown_code_first", "False"))
        show_qty = str2bool(get_param("alternative.dropdown_show_qty", "False"))
        if not code_first and not show_qty:
            return
        for product in self:
            # standard formatted name: "name\t--code--" (no muted part without a code)
            name, __, muted = (product.display_name or "").partition("\t--")
            muted = muted.removesuffix("--")
            if code_first and muted:
                name, muted = f"[{muted}] {name}", ""
            if show_qty and product.is_storable:
                qty = formatLang(self.env, product.qty_available, dp="Product Unit")
                stock = self.env._("Stock: %(qty)s %(uom)s", qty=qty, uom=product.uom_id.name)
                muted = f"{muted} · {stock}" if muted else stock
            product.display_name = f"{name}\t--{muted}--" if muted else name

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        res = super().name_search(name=name, domain=domain, operator=operator, limit=limit)
        return _name_search_alternative(
            self, res, name, domain, operator, limit, "product_tmpl_id.alternative_ids.name"
        )


class ProductAlternative(models.Model):
    _name = "product.alternative"
    _description = "Product alternative"

    # Trigram (GIN) index: product search uses `ilike '%code%'`, which a btree
    # cannot serve; GIN also accepts values longer than the btree row limit.
    name = fields.Char(string="Code", index="trigram")
    sequence = fields.Integer(string="sequence", default=10)
    product_tmpl_id = fields.Many2one("product.template", string="Product Template", ondelete="cascade", index=True)
    hide = fields.Boolean(string="Hide")

    @api.model
    def split_multi_codes(self, limit=5000):
        """Split records holding several codes on one line into one record per code.

        Called daily by the "Alternative: Split multi-code records" cron, in batches.
        The first code stays on the original record; the others become new records
        with the same product, sequence and hide flag. Codes the product already has
        are not created again.
        """
        domain = [
            ("name", "!=", False),
            "|",
            ("name", "like", ";"),
            ("name", "like", ","),
        ]
        records = self.search(domain, limit=limit)
        if not records:
            return True

        # Codes already present on the products involved, to avoid duplicates.
        existing = {}
        tmpl_ids = records.product_tmpl_id.ids
        if tmpl_ids:
            for data in self.search_read([("product_tmpl_id", "in", tmpl_ids)], ["name", "product_tmpl_id"]):
                tmpl_id = data["product_tmpl_id"] and data["product_tmpl_id"][0]
                existing.setdefault(tmpl_id, set()).add((data["name"] or "").strip())

        vals_list = []
        split_count = 0
        skipped = 0
        for record in records:
            name = (record.name or "").strip()
            codes = [c.strip() for c in _CODE_SEPARATOR_RE.split(name) if c.strip()]
            if not codes:
                continue
            if len(codes) == 1:
                # A single code with a stray delimiter around it ("12345, ").
                if codes[0] != record.name:
                    record.write({"name": codes[0]})
                continue

            tmpl_id = record.product_tmpl_id.id or False
            product_codes = existing.setdefault(tmpl_id, set())
            record.write({"name": codes[0]})
            product_codes.add(codes[0])
            for code in codes[1:]:
                if code in product_codes:
                    skipped += 1
                    continue
                product_codes.add(code)
                vals_list.append(
                    {
                        "name": code,
                        "product_tmpl_id": tmpl_id,
                        "sequence": record.sequence,
                        "hide": record.hide,
                    }
                )
            split_count += 1

        if vals_list:
            self.create(vals_list)
        _logger.info(
            "Split alternative codes: %s records split, %s new codes, %s duplicates skipped",
            split_count,
            len(vals_list),
            skipped,
        )
        return True
