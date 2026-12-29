1. On the product, open the **Quality Control** tab and fill in *Standard of Company*, *Data Sheet*,
   *Technical Specification* and *Standards*. The declaration prints only the references that are filled in.
2. For lot-tracked products, set the *Production Date* on the lot. It dates the
   declaration of that lot; when it is empty, the declaration takes today's date.
3. Print the declaration from the lot, the delivery to the customer or the posted customer invoice: **⚙ → Print → Declaration of
   Conformity**. The first print creates the declaration, numbered from the `DC/` sequence, in the company
   of that document. Later prints reuse it, so a lot keeps one number on every document. Receipts, returns,
   internal transfers, vendor bills, credit notes and draft invoices show a message and create nothing.
4. On a delivery, **Declaration of Conformity 2** prints one document for all its lines, with the lot,
   the expiration date and the storage conditions, and creates no records.
5. All declarations are listed in **Sales → Products → Declaration of Conformity**.
6. To print the code of the form at the end of the declaration, go to **Settings → Users & Companies → Companies**,
   open the company and fill in **Declaration of Conformity Form Code**. Leave it empty to print no code.

![Quality Control tab of the product with the four references highlighted](static/description/en/01_produs_control_calitate.png)
![Lot form with the Production Date highlighted](static/description/en/02_lot_data_producere.png)
![Declaration of Conformity printed from the lot](static/description/en/03_declaratie_din_lot.png)
![Print menu of a delivery with the two declarations highlighted](static/description/en/04_livrare_meniu_tiparire.png)
![Declarations printed from the delivery, one for the lot and one for the product without a lot](static/description/en/05_declaratie_din_livrare.png)
![Declaration of Conformity 2 for the whole delivery](static/description/en/06_declaratie_formular_2.png)
![Declarations printed from the posted invoice](static/description/en/07_declaratie_din_factura.png)
![List of declarations with number, date, product and lot](static/description/en/08_lista_declaratii.png)
![Form of a declaration](static/description/en/09_declaratie_formular.png)
![Company form with the Declaration of Conformity Form Code highlighted](static/description/en/10_companie_cod_formular.png)

Limits:

- Declarations are created when they are printed, not when the delivery or the invoice is validated.
- The quality references are not copied into the declaration: every print shows the current values of the
  product.
- The wording is fixed in the templates. It does not replace the EU declaration of conformity required for
  CE-marked products.
