# © 2026 Deltatech
# See README.rst file on the addons root folder for license details

{
    "name": "Kit Price on Sale Orders",
    "summary": "Compute product cost price in sale order line based on kit",
    "version": "19.0.0.0.7",
    "author": "Terrabit, Dan Stoica",
    "website": "https://www.terrabit.ro",
    "category": "Manufacturing/Manufacturing",
    # `mrp_account` furnizează `product.product._compute_bom_price`, folosit în
    # `_compute_purchase_price`. E `auto_install`, deci se instala din întâmplare
    # când era în bază și alt modul care îl cere explicit.
    # `sale_stock_margin` (auto_install, prezent oricum cu modulele de mai jos) pune costul la
    # confirmare și la livrare; fără dependență, ordinea celor două override-uri e întâmplătoare.
    # `sale_mrp` (tot auto_install) calculează cantitatea livrată și costul din livrare ale kitului.
    "depends": ["sale_margin", "sale_stock_margin", "sale_mrp", "mrp", "mrp_account"],
    "license": "OPL-1",
    "consultant_sheet": "simple",
    "data": [],
    "application": False,
    "installable": True,
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["dhongu", "danila12"],
}
