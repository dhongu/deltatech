# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

OPTIONS = {
    "sale_order_sms_post": "deltatech_sms_sale.sms_template_data_sale_order_post",
    "sale_order_sms_confirm": "deltatech_sms_sale.sms_template_data_sale_order_confirm",
}


def post_init_hook(env):
    """Give the companies that already exist the default templates.

    The columns of ``res.company`` get their default values before the data files create the templates: the
    options would be on without a template, and the settings, where it is required, could not be saved.
    """
    for option, xml_id in OPTIONS.items():
        template_field = f"{option}_template_id"
        companies = env["res.company"].search([(option, "=", True), (template_field, "=", False)])
        companies.write({template_field: env.ref(xml_id).id})
