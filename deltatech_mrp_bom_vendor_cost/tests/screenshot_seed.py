# © 2026 Terrabit
# See README.rst file on addons root folder for license details
"""Demo data of the screenshots, shared with the overhead bridge."""

from odoo import Command


def seed_desk(cls):
    """Desk with four components, vendor price breaks and one assembly operation."""
    company = cls.prepare_ro_company(name="Demo Mobilă SRL")
    env = cls.env
    admin = env.ref("base.user_admin")
    admin.write({"company_ids": [Command.link(company.id)], "company_id": company.id})
    # the screenshots are in RON; the currency cannot change on a database with journal items (demo data)
    assert company.currency_id.name == "RON", "Run the screenshots on a database without demo data"
    # a single active currency, so the vendor currency column is not shown
    env["res.currency"].search([("name", "!=", "RON")]).active = False
    for xmlid in (
        "mrp.group_mrp_manager",
        "mrp.group_mrp_routings",
        "product.group_product_manager",
        "purchase.group_purchase_manager",
        "uom.group_uom",
    ):
        admin.group_ids = [Command.link(env.ref(xmlid).id)]
    company.write({"account_sale_tax_id": False, "account_purchase_tax_id": False})
    cls.admin_env = env(user=admin, context=dict(env.context, lang="ro_RO", allowed_company_ids=company.ids))
    env = cls.admin_env
    partner = env["res.partner"].create
    board_vendor = partner({"name": "Panouri Carpați SRL", "is_company": True})
    metal_vendor = partner({"name": "Metalprofil Demo SRL", "is_company": True})
    edge_vendor = partner({"name": "Accesorii Lemn SRL", "is_company": True})

    def product(name, code, cost, vendor=None, prices=(), **vals):
        return env["product.product"].create(
            {
                "name": name,
                "default_code": code,
                "type": "consu",
                "is_storable": True,
                "standard_price": cost,
                "supplier_taxes_id": False,
                "taxes_id": False,
                "seller_ids": [
                    Command.create(
                        {
                            "partner_id": vendor.id,
                            "min_qty": qty,
                            "price": price,
                            "currency_id": company.currency_id.id,
                        }
                    )
                    for qty, price in prices
                ],
                **vals,
            }
        )

    board = product("Blat PAL 140 x 70 cm", "BL-140", 88.0, board_vendor, [(1, 85.0), (50, 78.0), (200, 72.0)])
    cls.leg = product("Picior metalic 72 cm", "PM-72", 23.0, metal_vendor, [(1, 22.0), (100, 19.0), (400, 17.0)])
    screws = product("Set șuruburi de montaj", "SM-01", 4.0, edge_vendor, [(100, 3.5), (500, 3.0)])
    # the vendor is known, but without a price
    edge = product(
        "Cant ABS 22 mm",
        "CA-22",
        1.8,
        edge_vendor,
        [(0, 0.0)],
        uom_id=env.ref("uom.product_uom_meter").id,
    )
    cls.desk = product("Birou Nord 140", "BN-140", 190.0, list_price=320.0)
    workcenter = env["mrp.workcenter"].create({"name": "Atelier montaj", "costs_hour": 60.0})
    cls.bom = env["mrp.bom"].create(
        {
            "product_tmpl_id": cls.desk.product_tmpl_id.id,
            "product_qty": 1,
            "bom_line_ids": [
                Command.create({"product_id": component.id, "product_qty": qty})
                for component, qty in ((board, 1), (cls.leg, 4), (screws, 1), (edge, 5))
            ],
            "operation_ids": [
                Command.create({"name": "Asamblare", "workcenter_id": workcenter.id, "time_cycle_manual": 15})
            ],
        }
    )
    env.flush_all()
    cls.act_bom = env.ref("mrp.mrp_bom_form_action").id
    cls.menu_bom = env.ref("mrp.menu_mrp_bom_form_action").id
    return company


def open_wizard(bom, quantity):
    """JS that opens the cost dialog of the bill of materials."""
    return """async () => {
    await odoo.__WOWL_DEBUG__.root.env.services.action.doAction(
        "deltatech_mrp_bom_vendor_cost.action_mrp_bom_vendor_cost",
        {additionalContext: {default_bom_id: BOM_ID, default_quantity: QUANTITY, dialog_size: "extra-large"}});
    await new Promise((r) => setTimeout(r, 2500));
    document.activeElement.blur();
}""".replace("BOM_ID", str(bom.id)).replace("QUANTITY", str(quantity))


def then_click(script, selector):
    """JS that runs ``script`` and then clicks on ``selector``."""
    return """async () => {
    await (SCRIPT)();
    document.querySelector("SELECTOR").click();
    await new Promise((r) => setTimeout(r, 2000));
}""".replace("SCRIPT", script).replace("SELECTOR", selector)
