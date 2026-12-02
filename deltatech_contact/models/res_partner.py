# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


import datetime

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class Partner(models.Model):
    _inherit = "res.partner"

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        if "parent_partner_id" in self.env.context:
            defaults["parent_id"] = self.env.context["parent_partner_id"]
        return defaults

    # @api.model
    # def _fields_view_get(self, view_id=None, view_type="form", toolbar=False, submenu=False):
    #     if (not view_id) and (view_type == "form") and self.env.context.get("simple_form"):
    #         view_id = self.env.ref("base.view_partner_simple_form").id
    #     res = super(Partner, self)._fields_view_get(
    #         view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu
    #     )
    #
    #     return res

    @api.constrains("cnp")
    def check_cnp(self):
        # la import in fisiere sa nu mai faca validarea
        if "install_mode" in self.env.context:
            return True
        res = True
        for contact in self:
            res = res and self.check_single_cnp(contact.cnp)
        if not res:
            raise ValidationError(self.env._("CNP invalid"))

    def _get_cnp_checksum(self, cnp):
        key = "279146358279"
        suma = 0
        for i in range(len(key)):
            suma += int(cnp[i]) * int(key[i])
        if suma % 11 == 10:
            rest = 1
        else:
            rest = suma % 11
        return rest

    @api.model
    def check_single_cnp(self, cnp):
        if not cnp or not cnp.strip():
            return True
        cnp = cnp.strip()
        if len(cnp) != 13 or not (cnp.isascii() and cnp.isdigit()):
            return False

        rest = self._get_cnp_checksum(cnp)

        ok = rest == int(cnp[12])
        return ok

    @api.model
    def _get_cnp_birthdate(self, cnp):
        """Birthdate encoded in a CNP, or False when it cannot be derived."""
        cnp = (cnp or "").strip()
        if len(cnp) < 7 or not (cnp.isascii() and cnp[:7].isdigit()):
            return False
        century = {"1": 1900, "2": 1900, "3": 1800, "4": 1800, "5": 2000, "6": 2000}.get(cnp[0])
        if not century:
            return False
        try:
            return datetime.date(century + int(cnp[1:3]), int(cnp[3:5]), int(cnp[5:7]))
        except ValueError:
            return False

    @api.onchange("cnp")
    def cnp_change(self):
        cnp = (self.cnp or "").strip()
        if len(cnp) < 7 or not (cnp.isascii() and cnp[:7].isdigit()):
            return
        birthdate = self._get_cnp_birthdate(cnp)
        if birthdate:
            self.birthdate = birthdate
        if cnp[0] in ("1", "3", "5", "7"):
            self.gender = "male"
        elif cnp[0] in ("2", "4", "6", "8"):
            self.gender = "female"

    @api.onchange("birthdate")
    def birthdate_change(self):
        # The CNP typed by the user is never rewritten: only a valid CNP whose
        # date digits differ from the birthdate edited by hand is adjusted.
        cnp = (self.cnp or "").strip()
        if not self.birthdate or len(cnp) != 13 or not self.check_single_cnp(cnp) or cnp[0] not in "123456":
            return
        if self._get_cnp_birthdate(cnp) == self.birthdate:
            return
        cnp = cnp[0] + self.birthdate.strftime("%y%m%d") + cnp[7:12]
        self.cnp = cnp + str(self._get_cnp_checksum(cnp))

    cnp = fields.Char(string="CNP", size=13)

    id_series = fields.Char(string="ID series", size=2)
    id_nr = fields.Char(string="ID Nr", size=12)
    id_issued_by = fields.Char(string="ID Issued by", size=20)
    id_issued_at = fields.Date(string="ID Issued at")
    mean_transp = fields.Char(string="Mean Transport", size=12)
    is_department = fields.Boolean(string="Is Department")  # backport from v14
    birthdate = fields.Date(string="Birthdate")

    gender = fields.Selection([("male", "Male"), ("female", "Female"), ("other", "Other")])

    # nu se mai afiseaza compania la contacte
    def _get_complete_name(self):
        self.ensure_one()
        partner = self
        get_param = self.env["ir.config_parameter"].sudo().get_param
        if self.type == "contact" and get_param("contact.get_name_only", default=False):
            partner = self.with_context(partner_display_name_hide_company=True)
        return super(Partner, partner)._get_complete_name()

    def _compute_display_name(self):
        res = super()._compute_display_name()
        for partner in self:
            context = self.env.context
            name = partner.display_name
            if context.get("show_phone", False):
                if partner.phone:
                    name = f"{name}\n<{partner.phone}>"
            if context.get("show_category") and partner.category_id:
                cat = []
                for category in partner.category_id:
                    cat.append(category.name)
                name = name + "\n[" + ",".join(cat) + "]"
            if context.get("address_inline"):
                name = name.replace("\n", ", ")
            partner.display_name = name
        return res

    # def _get_name(self):
    #     partner = self
    #     context = self.env.context
    #     name = super()._get_name()
    #
    #     if context.get("show_phone", False):
    #         if partner.phone:
    #             name = f"{name}\n<{partner.phone}>"
    #     if context.get("show_category") and partner.category_id:
    #         cat = []
    #         for category in partner.category_id:
    #             cat.append(category.name)
    #         name = name + "\n[" + ",".join(cat) + "]"
    #     if context.get("address_inline"):
    #         name = name.replace("\n", ", ")
    #     return name

    # @api.model
    # def name_search(self, name="", args=None, operator="ilike", limit=100):
    #     res_vat = []
    #     if name and len(name) > 2:
    #         partner_ids = self.search([("vat", "ilike", name), ("is_company", "=", True)], limit=10)
    #         if partner_ids:
    #             res_vat = partner_ids.name_get()
    #     res = super().name_search(name, args, operator=operator, limit=limit) + res_vat
    #     return res

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            # on file import the validation is skipped: an invalid CNP is cleared
            if "install_mode" in self.env.context and values.get("cnp"):
                if not self.check_single_cnp(values["cnp"]):
                    values["cnp"] = ""
        return super().create(vals_list)
