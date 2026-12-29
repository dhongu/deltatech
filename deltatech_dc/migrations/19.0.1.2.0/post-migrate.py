def migrate(cr, version):
    """The form code was fixed in the report. Keep it for the existing companies, so their
    printed declarations do not change; it can be edited or removed on the company."""
    cr.execute("UPDATE res_company SET dc_form_code = 'F(PP 7.5/4.4.6-01)03' WHERE dc_form_code IS NULL")
