Type whatever identifies the goods into any field that picks a product variant — a purchase order
line, a stock move, the *Product Variant* column of a sales order line, or the *Product* filter of an
order list. On a sales order, the default *Product* column picks the template: typing a value finds
the template carrying it, and the variant is chosen in the product configurator.

- `gala` → every variant carrying the value *Gala Mast*, across all templates that use it.
- `apples gala` → only the apple variants, the pears are dropped.
- `apples gala 80` → the single variant that is also size *80/85 mm*.
- `GALA-13` → still matches the internal reference first, exactly as before.

The words can come in any order and part of a value is enough: `ga` matches *Gala Mast*. Words
are ANDed, so adding one always narrows the result, never widens it.

1. Every attribute is searchable by default. Open one in *Purchase → Configuration → Products →
   Attributes* (or the same menu under *Sales* or *Inventory*): the **Searchable** box is checked.

   ![Attribute form of Variety: the Searchable label (1), its box checked; the attribute values are Gala Mast and Idared](static/description/en/01_atribut_cautabil.png)

2. On a request for quotation, click **Add a product** and type a value in the **Product** field,
   here the size `70/75`. Both apple variants of that size are found, and so are the pears: they come
   in a single size, so the value is not in their name, yet they carry it.

   ![Purchase order line: 70/75 typed in the Product field; the suggestions (1) list Apples (Gala Mast, 70/75 mm), Apples (Idared, 70/75 mm) and Pears](static/description/en/02_cautare_dupa_valoare.png)

3. Mix words to narrow it down: `apples gala 80` leaves the single variant that matches all three.

   ![Purchase order line: apples gala 80 typed in the Product field; the suggestions (1) list only Apples (Gala Mast, 80/85 mm)](static/description/en/03_cautare_cuvinte_amestecate.png)

4. Clear **Searchable** on an attribute whose values are too generic to search on, such as a quality
   grade named `I` or `II`. Its values stop matching; the other attributes keep working.

   ![Attribute form of Quality grade: the Searchable label (1), its box cleared; the values are I and II](static/description/en/04_atribut_necautabil.png)

The search box of the *Product Variants* list is not changed: its *Product* field still looks at the
name, the internal reference and the barcode; use its *Attribute Values* field to filter on values.
