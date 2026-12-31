from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """The DC/ sequence is loaded with noupdate="1" and was bound to the company of the
    install, so declarations created in another company got the number "New". Since the
    declarations are created in the company of the source document, share the sequence."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    sequence = env.ref("deltatech_dc.sequence_dc", raise_if_not_found=False)
    if sequence and sequence.company_id:
        sequence.company_id = False
