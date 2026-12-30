from odoo.tools.parse_version import parse_version


def migrate(cr, version):
    """The form code was fixed in the report. Keep it for the existing companies, so their
    printed declarations do not change; it can be edited or removed on the company.

    Databases upgraded from 19.0.1.2.0 or later already have the field: an empty code was
    chosen by the user, so leave it empty."""
    if version.startswith("19.0.") and parse_version(version) >= parse_version("19.0.1.2.0"):
        return
    cr.execute("UPDATE res_company SET dc_form_code = 'F(PP 7.5/4.4.6-01)03' WHERE dc_form_code IS NULL")
