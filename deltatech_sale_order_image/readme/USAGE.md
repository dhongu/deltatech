1. Open the product (**Sales > Products > Products**) and upload its image. For variants, the
   variant image is used.
2. Create a quotation (**Sales > Orders > Quotations**) with product lines, sections and notes.
3. Print it with the **Print** button (on a confirmed order, from the ⚙ menu > **Print**). Each product line shows its image,
   at most 50 px wide, in the first column. The same PDF goes out by email, and the pro-forma invoice shows the image too. Lines without an image keep an empty cell, and
   section, note and combo rows span the whole table.
4. To print without images, clear **Include image** in **Sales > Configuration > Settings**
   (Quotations & Orders). The option is on by default and is set per company.

The lines of the quotation form show the image in the optional *Image* column. The quotation opened from the
customer portal shows it at the start of the description, with the same **Include image** option as the PDF.

Odoo 20 also has its own option, **Display Product Images** (same settings page), which shows the image inside the product cell, in the PDF and on the portal. Do not enable both: with both on, the image is printed twice in the PDF. The portal shows it only once.
