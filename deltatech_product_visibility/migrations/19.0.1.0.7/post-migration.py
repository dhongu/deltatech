# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Give the default criteria an English name, with the Romanian one as translation.

Up to 19.0.1.0.6 the default criteria were created with Romanian names, stored as
the source (``en_US``) value, so the English interface showed them in Romanian.
The data file is ``noupdate="1"``, so an upgrade does not rewrite them.

For each default criterion whose source name is still the old Romanian text, this
script sets the English name as source and keeps the Romanian text as ``ro_RO``.
A criterion renamed by the customer is left as it is.
"""

NAMES = {
    "criterion_seo": (
        "SEO complet (titlu + descriere + cuvinte cheie)",
        "Complete SEO (title + description + keywords)",
    ),
    "criterion_main_image": ("Imagine principală", "Main image"),
    "criterion_website_description": ("Descriere website (amplă)", "Website description (long)"),
    "criterion_public_category": ("Categorie publică", "Public category"),
    "criterion_gallery": ("Galerie de imagini (≥ 2)", "Image gallery (≥ 2)"),
    "criterion_ecommerce_description": ("Descriere eCommerce (scurtă)", "eCommerce description (short)"),
    "criterion_sale_price": ("Preț de vânzare setat", "Sales price set"),
    "criterion_default_code": ("Cod produs (SKU)", "Internal reference (SKU)"),
}


def migrate(cr, version):
    if not version:
        return
    for xmlid, (name_ro, name_en) in NAMES.items():
        cr.execute(
            """
            UPDATE deltatech_product_visibility_criterion c
               SET name = c.name || jsonb_build_object('en_US', %(en)s::text, 'ro_RO', %(ro)s::text)
              FROM ir_model_data d
             WHERE d.module = 'deltatech_product_visibility'
               AND d.name = %(xmlid)s
               AND d.model = 'deltatech.product.visibility.criterion'
               AND d.res_id = c.id
               AND c.name->>'en_US' = %(ro)s
            """,
            {"en": name_en, "ro": name_ro, "xmlid": xmlid},
        )
