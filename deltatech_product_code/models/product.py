# ©  2008-2019 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


import random
import re
from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import SQL

# cate coduri ocupate se sar pe rand, inainte de a muta secventa
CODE_SKIP_LIMIT = 1000
# cat de departe de numarul curent cauta rezerva codul cel mai mare
CODE_SYNC_WINDOW = 100000


class ProductCategory(models.Model):
    _inherit = "product.category"

    sequence_id = fields.Many2one("ir.sequence", string="Code Sequence")
    generate_barcode = fields.Boolean()
    prefix_barcode = fields.Char(
        default="20",
        size=2,
        help="Prefixes 20-29 are reserved by GS1 for internal use; 40-44 belong to GS1 Germany.",
    )
    barcode_random = fields.Boolean(default=True)
    barcode_source = fields.Selection(
        [("internal", "Internal prefix"), ("gs1", "GS1 company prefix")],
        default="internal",
        required=True,
        help="Internal prefix: the barcode is built from the prefix and the internal reference (or a random number).\n"
        "GS1 company prefix: the barcode is the next free GTIN-13 in the range of the GS1 company prefix.",
    )
    gs1_company_prefix = fields.Char(
        string="GS1 Company Prefix",
        help="Company prefix received from GS1 (e.g. 594xxxx). The GTIN-13 codes are allocated in its range.",
    )
    gs1_available_count = fields.Integer(string="Free GTIN Codes", compute="_compute_gs1_available_count")

    @api.constrains("barcode_source", "gs1_company_prefix")
    def _check_gs1_company_prefix(self):
        for categ in self.filtered(lambda c: c.barcode_source == "gs1"):
            prefix = categ.gs1_company_prefix or ""
            if not prefix.isdigit() or not 6 <= len(prefix) <= 11:
                raise ValidationError(self.env._("The GS1 company prefix must have between 6 and 11 digits."))

    @api.depends("barcode_source", "gs1_company_prefix")
    def _compute_gs1_available_count(self):
        template = self.env["product.template"]
        for categ in self:
            prefix = categ.gs1_company_prefix or ""
            if categ.barcode_source != "gs1" or not prefix.isdigit() or not 6 <= len(prefix) <= 11:
                categ.gs1_available_count = 0
                continue
            capacity = 10 ** (12 - len(prefix))
            last_reference = template._get_gs1_last_reference(prefix)
            categ.gs1_available_count = capacity - 1 - last_reference if last_reference >= 0 else capacity


def _conflicting_company(company_a, company_b):
    """Doua coduri intra in conflict daca apartin aceleiasi companii sau daca
    cel putin unul e partajat (company_id = False) -- in PostgreSQL NULL != NULL,
    deci o constrangere SQL unique(default_code, active, company_id) NU prinde
    duplicatele cu company_id NULL. De aceea verificam in Python."""
    return not company_a or not company_b or company_a == company_b


def _check_unique_default_code(records, company_of):
    """Verifica unicitatea default_code pe un recordset, cu O SINGURA interogare
    (nu una per inregistrare), ca sa scaleze la import/scriere in lot pe baze mari.
    `company_of(rec)` intoarce compania inregistrarii."""
    to_check = records.filtered(lambda p: p.default_code and p.active)
    if not to_check:
        return
    # grupul din deltatech_product_unique_code permite coduri duplicate; modulul nu
    # e dependenta, deci grupul se cauta optional
    bypass_group = records.env.ref(
        "deltatech_product_unique_code.group_product_duplicate_code", raise_if_not_found=False
    )
    if bypass_group and bypass_group in records.env.user.group_ids:
        return
    codes = list({p.default_code for p in to_check})
    # Uniqueness is over (default_code, active, company_id): an active and an
    # archived product may share a code (see show_not_unique). Force active_test
    # so ambient active_test=False (e.g. during marketplace import) does not make
    # archived records collide with active ones.
    by_code = defaultdict(list)
    for rec in records.with_context(active_test=True).search([("default_code", "in", codes)]):
        by_code[rec.default_code].append(rec)
    for product in to_check:
        company = company_of(product)
        for other in by_code[product.default_code]:
            if other.id != product.id and _conflicting_company(company, company_of(other)):
                raise ValidationError(
                    records.env._(
                        "Internal Reference '%(code)s' already exists on product '%(name)s'!",
                        code=product.default_code,
                        name=other.display_name,
                    )
                )


class ProductTemplate(models.Model):
    _inherit = "product.template"

    # index pe default_code (campul standard e stored dar neindexat) -- necesar
    # ca search-ul din constrangere sa fie rapid pe baze mari
    default_code = fields.Char(index=True)

    @api.constrains("default_code", "active", "company_id")
    def _check_default_code_unique(self):
        _check_unique_default_code(self, lambda p: p.company_id)

    @api.model
    def _is_code_used(self, code):
        # se cauta in toate companiile, inclusiv printre produsele arhivate
        return bool(
            self.env["product.product"]
            .sudo()
            .with_context(active_test=False)
            .search_count([("default_code", "=", code)], limit=1)
        )

    @api.model
    def _sync_code_sequence(self, sequence):
        """Rezerva pentru un bloc mare de coduri consecutive deja folosite.

        Muta secventa peste cel mai mare numar folosit cu prefixul/sufixul ei, dar doar in
        fereastra [urmatorul, urmatorul + CODE_SYNC_WINDOW): un cod izolat, mult mai mare (import
        vechi, cod scris de mana, produs arhivat), nu trebuie sa duca contorul dupa el.
        """
        if sequence.use_date_range:
            return
        prefix, suffix = sequence._get_prefix_suffix()
        pattern = "^" + re.escape(prefix) + "([0-9]{1,18})" + re.escape(suffix) + "$"
        current = sequence.number_next_actual
        query = SQL(
            """SELECT max(number) FROM (
                   SELECT substring(default_code FROM %(pattern)s)::bigint AS number
                     FROM product_product WHERE default_code ~ %(pattern)s
               ) codes WHERE number >= %(low)s AND number < %(high)s""",
            pattern=pattern,
            low=current,
            high=current + CODE_SYNC_WINDOW,
        )
        self.env.cr.execute(query)
        max_number = self.env.cr.fetchone()[0] or 0
        if max_number >= current:
            sequence.sudo().write({"number_next_actual": max_number + 1})

    @api.model
    def _get_free_code(self, sequence):
        """Urmatorul cod liber al secventei: sare doar peste codurile ocupate, nu peste cel mai mare."""
        for _attempt in range(CODE_SKIP_LIMIT):
            code = sequence.next_by_id()
            if not code or not self._is_code_used(code):
                return code
        # bloc lung de coduri consecutive ocupate (de ex. dupa un import): se muta secventa in fereastra
        self._sync_code_sequence(sequence)
        code = sequence.next_by_id()
        if code and self._is_code_used(code):
            raise UserError(
                self.env._(
                    "No free code found in the sequence %(sequence)s after the code %(code)s. "
                    "Check the next number of the sequence.",
                    sequence=sequence.display_name,
                    code=code,
                )
            )
        return code

    @api.model
    def _get_gs1_last_reference(self, prefix):
        """Cel mai mare numar de articol folosit in plaja prefixului GS1 (-1 daca plaja e goala).

        Se cauta in codurile de bare ale variantelor (inclusiv arhivate) si ale ambalajelor.
        """
        pattern = f"^{prefix}([0-9]{{{12 - len(prefix)}}})[0-9]$"
        query = SQL(
            """SELECT max(substring(barcode FROM %(pattern)s)::bigint) FROM (
                   SELECT barcode FROM product_product WHERE barcode ~ %(pattern)s
                   UNION ALL
                   SELECT barcode FROM product_uom WHERE barcode ~ %(pattern)s
               ) AS codes""",
            pattern=pattern,
        )
        self.env.cr.execute(query)
        last_reference = self.env.cr.fetchone()[0]
        return -1 if last_reference is None else last_reference

    @api.model
    def _get_free_gs1_barcode(self, prefix):
        """Urmatorul GTIN-13 liber din plaja prefixului GS1 al companiei."""
        self.env["product.product"].flush_model(["barcode"])
        self.env["product.uom"].flush_model(["barcode"])
        # doua produse create simultan nu trebuie sa primeasca acelasi cod
        self.env.cr.execute(SQL("SELECT pg_advisory_xact_lock(hashtext(%s))", "gs1_gtin:" + prefix))
        reference = self._get_gs1_last_reference(prefix) + 1
        # la crearea in lot produsele nu sunt inca in baza de date: se continua
        # dupa ultima referinta alocata in acelasi create (vezi ProductProduct.create)
        pending = self.env.context.get("gs1_pending_references")
        if pending is not None and prefix in pending:
            reference = max(reference, pending[prefix] + 1)
        reference_length = 12 - len(prefix)
        if reference >= 10**reference_length:
            raise UserError(
                self.env._(
                    "All GTIN codes of the GS1 company prefix %(prefix)s are used. Request a new prefix from GS1.",
                    prefix=prefix,
                )
            )
        if pending is not None:
            pending[prefix] = reference
        barcode = prefix + str(reference).zfill(reference_length) + "0"
        return self.env["barcode.nomenclature"].sanitize_ean(barcode)

    @api.model
    def get_new_code(self, categ, default_code, barcode):
        values = {}
        if not default_code or default_code in ["/", "auto"] or self.env.context.get("force_code", False):
            # variants coded from attribute values do not consume the category sequence
            if categ.sequence_id and not self.env.context.get("skip_code_sequence"):
                default_code = self._get_free_code(categ.sequence_id)
                values["default_code"] = default_code

        if not barcode or barcode == "/" or barcode == "auto":
            if categ.generate_barcode and categ.barcode_source == "gs1":
                values["barcode"] = self._get_free_gs1_barcode(categ.gs1_company_prefix)
            elif categ.generate_barcode:
                if not default_code or categ.barcode_random:
                    default_code = "%0.10d" % random.randint(0, 999999999999)  # noqa UP031
                barcode = "".join([s for s in default_code if s.isdigit()])
                barcode = categ.prefix_barcode[:2] + barcode.zfill(10) + "0"
                barcode = self.env["barcode.nomenclature"].sanitize_ean(barcode)
                # verificare unicitate cod de bare
                if self.env["product.template"].search([("barcode", "=", barcode)]):
                    barcode = False
                values["barcode"] = barcode

        return values

    def button_new_code(self):
        self._check_no_reference_root()
        for product in self:
            values = self.env["product.template"].get_new_code(product.categ_id, product.default_code, product.barcode)
            product.write(values)
            product.product_variant_ids.write(values)

    # # codificare automata  la creare
    # @api.model_create_multi
    # def create(self, vals_list):
    #     create_product_product = self.env.context.get("create_product_product", False)
    #     product_product_with_code = self.env.context.get("product_procut_with_code", False)
    #     if not create_product_product and not product_product_with_code:
    #         for vals in vals_list:
    #             if "default_code" not in vals or vals["default_code"] in [
    #                 "/",
    #                 "",
    #                 False,
    #             ]:
    #                 categ_id = vals.get("categ_id")
    #                 if categ_id:
    #                     categ = self.env["product.category"].browse(categ_id)
    #                     default_code = vals.get("default_code", False)
    #                     barcode = vals.get("barcode", False)
    #                     attribute_lines_ids = vals.get("attribute_line_ids", [])
    #                     pass_code_for_template = False
    #                     for attribute_lines_id in attribute_lines_ids:
    #                         attribute_id = attribute_lines_id[2].get("attribute_id", False)
    #                         if attribute_id:
    #                             attribute = self.env["product.attribute"].browse(attribute_id)
    #                             if attribute and attribute.create_variant in ["always", "dynamic"]:
    #                                 if len(attribute_lines_id[2].get("value_ids")) > 1:
    #                                     pass_code_for_template = True
    #                                     break
    #                     if pass_code_for_template:
    #                         continue
    #                     values = self.env["product.template"].get_new_code(categ, default_code, barcode)
    #                     vals.update(values)
    #
    #     return super().create(vals_list)

    def force_new_code(self):
        self.with_context(force_code=True).button_new_code()

    @api.model
    def show_not_unique(self):
        self.flush_model(["default_code", "active", "company_id"])
        query = SQL(
            """
             SELECT id FROM
              (SELECT id, count(*)
                   OVER   (PARTITION BY  default_code, active, company_id) AS count
                    FROM product_template)
               tableWithCount
              WHERE tableWithCount.count > 1;
        """
        )
        self.env.cr.execute(query)
        product_ids = [x[0] for x in self.env.cr.fetchall()]

        action = self.env.ref("deltatech_product_code.action_force_new_code")
        action.create_action()

        action = self.env["ir.actions.actions"]._for_xml_id("product.product_template_action")

        action["domain"] = [("id", "in", product_ids)]
        action["context"] = self.env.context
        return action

    reference_root = fields.Char(
        string="Variant Reference Root",
        copy=False,
        help="When filled in, the internal reference of each new variant is this root followed by "
        "the codes of its attribute values.",
    )
    variant_reference_warning = fields.Text(compute="_compute_variant_reference_warning")

    @api.depends(
        "reference_root",
        "product_variant_ids.default_code",
        "attribute_line_ids.value_ids.reference_code",
        "attribute_line_ids.attribute_id.use_in_reference",
        "attribute_line_ids.attribute_id.sequence",
    )
    def _compute_variant_reference_warning(self):
        for template in self:
            warnings = []
            if template.reference_root and template._origin.id:
                lines = template._origin.product_variant_ids._get_variant_reference_preview()
                missing = sorted({name for line in lines for name in line["missing"]})
                duplicates = sorted({line["new_code"] for line in lines if line["state"] == "duplicate"})
                outdated = len([line for line in lines if line["state"] in ("change", "manual")])
                if missing:
                    warnings.append(self.env._("Values without reference code: %s", ", ".join(missing)))
                if duplicates:
                    warnings.append(self.env._("Duplicate references: %s", ", ".join(duplicates)))
                if outdated:
                    warnings.append(
                        self.env._("Variants whose reference differs from the root and the codes: %s", outdated)
                    )
            template.variant_reference_warning = "\n".join(warnings) or False

    def _check_no_reference_root(self):
        rooted = self.filtered("reference_root")
        if rooted:
            raise UserError(
                self.env._(
                    "The references of these products are built from a reference root and attribute codes: "
                    "%s. Use Recalculate Variant References.",
                    ", ".join(rooted.mapped("display_name")),
                )
            )

    def action_generate_reference_root(self):
        for template in self.filtered(lambda t: not t.reference_root):
            sequence = template.categ_id.sequence_id
            if not sequence:
                raise UserError(
                    self.env._("Set a code sequence on the category of %s or type the root.", template.display_name)
                )
            template.reference_root = self._get_free_code(sequence)

    def action_recalculate_variant_reference(self):
        wizard = self.env["variant.reference.wizard"]._create_from_variants(self.product_variant_ids)
        return wizard._get_action()

    @api.model_create_multi
    def create(self, vals_list):
        templates = super().create(vals_list)
        # a reference typed (or imported) together with the root wins over the composed one
        for template, vals in zip(templates, vals_list):
            code = vals.get("default_code")
            if code and template.reference_root and len(template.product_variant_ids) == 1:
                template.product_variant_ids.default_code = code
        return templates

    def _create_variant_ids(self):
        rooted = self.filtered("reference_root")
        if not rooted:
            return super()._create_variant_ids()
        before = rooted.with_context(active_test=False).product_variant_ids
        res = super(ProductTemplate, self.with_context(defer_variant_reference=True))._create_variant_ids()
        new_variants = rooted.with_context(active_test=False).product_variant_ids - before
        new_variants.with_context(defer_variant_reference=False)._fill_variant_reference()
        return res


class ProductProduct(models.Model):
    _inherit = "product.product"

    @api.constrains("default_code", "active")
    def _check_default_code_unique(self):
        _check_unique_default_code(self, lambda p: p.product_tmpl_id.company_id)

    # la crearea unei variante nu se codifica automat si produsul
    # codificare automata  la creare
    @api.model_create_multi
    def create(self, vals_list):
        # In 18.0 this guard was absent — the sequence would overwrite any manually set default_code.
        # In 19.0 we preserve the manually set code (behavior kept intentionally).
        # referintele GS1 alocate in acest lot, pe prefix -- produsele nu sunt inca in
        # baza de date, deci fara ele toate ar primi acelasi GTIN
        code_model = self.env["product.template"]
        if "gs1_pending_references" not in self.env.context:
            code_model = code_model.with_context(gs1_pending_references={})
        # positions of the variants that get their reference from the attribute values
        rooted = []
        for index, vals in enumerate(vals_list):
            if "default_code" not in vals or vals["default_code"] in ["/", "", False]:
                if self._get_reference_root_template(vals):
                    vals.pop("default_code", None)
                    rooted.append(index)
                    continue
                categ_id = vals.get("categ_id")
                # categoria in product.product apare la crearea din campuri legate de product.product, ex pe linie de vanzare
                if categ_id:
                    categ = self.env["product.category"].browse(categ_id)
                    default_code = vals.get("default_code", False)
                    barcode = vals.get("barcode", False)
                    values = code_model.get_new_code(categ, default_code, barcode)
                    vals.update(values)
                elif "product_tmpl_id" in vals and vals.get("product_tmpl_id"):
                    # daca se creaza variante din tempalte ele nu o sa aiba categorie asa ca testam pe template daca are categorie de generare coduri
                    template = self.env["product.template"].browse(vals.get("product_tmpl_id"))
                    force_code_template = False
                    if (
                        template.attribute_line_ids and len(vals_list) == 1 and not template.default_code
                    ):  # daca sunt atribute si se genereaza o singura varianta o sa incerce sa faca sanitize si se sterge referinta
                        force_code_template = True
                    categ = template.categ_id
                    ignore_code_template = False
                    dynamic_attributes = template.attribute_line_ids.filtered(
                        lambda x: x.attribute_id.create_variant == "dynamic"
                    )
                    if any(len(dynamic_attribute.value_ids) > 1 for dynamic_attribute in dynamic_attributes):
                        ignore_code_template = True
                    if categ:  # nu cred ca poate sa fie fata dar prefer sa nu aflu
                        if not template.default_code or ignore_code_template:
                            values = code_model.get_new_code(
                                categ, vals.get("default_code", False), vals.get("barcode", False)
                            )
                            if force_code_template:
                                template.write(values)
                            vals.update(values)
        variants = super().create(vals_list)
        # for _create_variant_ids the codes are filled after the replaced variants are archived
        if rooted and not self.env.context.get("defer_variant_reference"):
            self.browse([variants[index].id for index in rooted])._fill_variant_reference()
        return variants

    def button_new_code(self):
        self.product_tmpl_id._check_no_reference_root()
        for product in self:
            values = self.env["product.template"].get_new_code(product.categ_id, product.default_code, product.barcode)
            product.write(values)

    def force_new_code(self):
        self.with_context(force_code=True).button_new_code()

    @api.model
    def show_not_unique(self):
        self.flush_model(["default_code", "active"])
        self.env["product.template"].flush_model(["company_id"])
        # product_product nu are coloana company_id (e related pe template)
        query = SQL(
            """
             SELECT id FROM
              (SELECT pp.id, count(*)
                   OVER   (PARTITION BY  pp.default_code, pp.active, pt.company_id) AS count
                    FROM product_product pp
                    JOIN product_template pt ON pt.id = pp.product_tmpl_id)
               tableWithCount
              WHERE tableWithCount.count > 1;
        """
        )
        self.env.cr.execute(query)
        product_ids = [x[0] for x in self.env.cr.fetchall()]

        action = self.env.ref("deltatech_product_code.action_force_new_code_product")
        action.create_action()

        action = self.env["ir.actions.actions"]._for_xml_id("product.product_variant_action")

        action["domain"] = [("id", "in", product_ids)]
        action["context"] = self.env.context
        return action

    variant_reference_generated = fields.Char(
        copy=False,
        readonly=True,
        help="Last reference composed from the attribute codes. A different internal reference was set by hand "
        "or by another source and is not overwritten without confirmation.",
    )

    @api.model
    def _get_reference_root_template(self, vals):
        template = self.env["product.template"].browse(vals.get("product_tmpl_id"))
        return template.filtered("reference_root")

    def _compose_variant_reference(self):
        """Return (reference, names of the values without code). The reference is False if incomplete."""
        self.ensure_one()
        template = self.product_tmpl_id
        root = (template.reference_root or "").strip()
        if not root:
            return False, []
        values = self.product_template_attribute_value_ids.filtered(
            lambda v: v.attribute_id.use_in_reference and v.attribute_id.create_variant != "no_variant"
        ).sorted(lambda v: (v.attribute_id.sequence, v.attribute_id.id))
        parts = [root]
        missing = []
        for value in values:
            code = (value.product_attribute_value_id.reference_code or "").strip()
            if code:
                parts.append(code)
            else:
                missing.append(f"{value.attribute_id.name}: {value.name}")
        if missing:
            return False, missing
        company = template.company_id or self.env.company
        separator = company.variant_code_separator
        return ("" if separator == "none" else separator).join(parts), []

    def _get_variant_reference_preview(self):
        """One dict per variant of a product with reference root: what a recalculation would do.

        States: unchanged, change, manual (reference not composed by the module), missing_code, duplicate.
        """
        lines = []
        for variant in self.filtered(lambda p: p.product_tmpl_id.reference_root):
            new_code, missing = variant._compose_variant_reference()
            if missing:
                state = "missing_code"
            elif new_code == variant.default_code:
                state = "unchanged"
            elif variant.default_code and variant.default_code != variant.variant_reference_generated:
                state = "manual"
            else:
                state = "change"
            lines.append({"product": variant, "new_code": new_code, "missing": missing, "state": state})

        codes = list({line["new_code"] for line in lines if line["new_code"]})
        if not codes:
            return lines
        # how many variants of the set would end up with each composed code
        counts = defaultdict(int)
        for line in lines:
            if line["new_code"]:
                counts[line["new_code"]] += 1
        others = defaultdict(list)
        # deltatech_product_unique_code also refuses the codes of archived products (no dependency on it)
        bypass_group = self.env.ref(
            "deltatech_product_unique_code.group_product_duplicate_code", raise_if_not_found=False
        )
        archived_count = bool(bypass_group) and bypass_group not in self.env.user.group_ids
        products = self.env["product.product"].sudo().with_context(active_test=not archived_count)
        own_ids = {line["product"].id for line in lines}
        for other in products.search([("default_code", "in", codes), ("id", "not in", list(own_ids))]):
            others[other.default_code].append(other.product_tmpl_id.company_id)
        for line in lines:
            code = line["new_code"]
            company = line["product"].product_tmpl_id.company_id
            if code and (counts[code] > 1 or any(_conflicting_company(company, c) for c in others[code])):
                line["state"] = "duplicate"
        return lines

    def _fill_variant_reference(self):
        """Complete the empty references of new variants. Existing references are never touched here.

        Variants with a value without code or with a duplicate reference stay empty: variant creation
        (imports, connectors, sales orders) must not fail because of the coding.
        """
        variants = self.exists().filtered(lambda p: p.active and not p.default_code)
        if not variants:
            return
        # the whole template is needed to see the duplicates between old and new variants
        preview = variants.product_tmpl_id.product_variant_ids._get_variant_reference_preview()
        problems = defaultdict(list)
        for line in preview:
            variant = line["product"]
            if variant not in variants:
                continue
            if line["state"] == "change":
                variant.write({"default_code": line["new_code"], "variant_reference_generated": line["new_code"]})
            elif line["state"] == "duplicate":
                problems[variant.product_tmpl_id].append(
                    self.env._("duplicate reference %(code)s", code=line["new_code"])
                )
            elif line["state"] == "missing_code":
                problems[variant.product_tmpl_id].append(
                    self.env._("values without reference code: %s", ", ".join(line["missing"]))
                )
        for template, messages in problems.items():
            template.message_post(
                body=self.env._(
                    "Some new variants were left without internal reference: %s", "; ".join(sorted(set(messages)))
                )
            )
        variants._fill_variant_barcode()

    def _fill_variant_barcode(self):
        code_model = self.env["product.template"].with_context(skip_code_sequence=True, gs1_pending_references={})
        for variant in self.filtered(lambda p: not p.barcode and p.categ_id.generate_barcode):
            # composed references are not numbers: the internal barcode is random for them
            code = variant.default_code or ""
            code = code if code.isdigit() and len(code) <= 10 else False
            values = code_model.get_new_code(variant.categ_id, code, False)
            if values.get("barcode"):
                variant.barcode = values["barcode"]

    def action_recalculate_variant_reference(self):
        wizard = self.env["variant.reference.wizard"]._create_from_variants(self)
        return wizard._get_action()
