# ©  2026 Deltatech
# See README.rst file on addons root folder for license details


def post_init_hook(env):
    """On installation each company gets its own currency as price list currency."""
    for company in env["res.company"].with_context(active_test=False).search([]):
        if not company.price_currency_id:
            company.price_currency_id = company.currency_id
