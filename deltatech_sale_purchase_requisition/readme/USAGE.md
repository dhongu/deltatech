1. Open a quotation in *Sales > Orders > Quotations*. While it is in the *Quotation* or *Quotation
   Sent* state, the header shows the *Create RFQ* button. Once at least one RFQ is linked to the
   quotation, the *RFQs* smart button shows how many there are.

   ![Quotation of the customer Agro Prod SRL with the Echipamente and Servicii sections, with the Create RFQ button and the RFQs smart button showing 2 highlighted](static/description/en/01_oferta_buton_creeaza_cdo.png)

2. Click *Create RFQ*. A new request for quotation opens, not saved yet, with the quotation lines whose
   product has *Purchase* ticked and a quantity above zero, with their description, unit of measure
   and quantity, and the quotation number as source. Sections, notes and products that cannot be
   purchased are skipped. Pick the *Vendor*: the unit price is then computed by the standard purchase
   rules (the product's vendor prices, if any). Check the prices and save. Click *Create RFQ* again
   to ask another vendor.

   ![New request for quotation started from the quotation, with the empty Vendor field highlighted and the two purchasable lines at a unit price of 0.00](static/description/en/02_cerere_oferta_precompletata.png)

3. Click the *RFQs* smart button on the quotation. With one RFQ it opens directly; with several, the
   list shows them, each with the quotation number in the *Source* column. Open the chosen RFQ and go
   on with the standard purchase flow (*Send RFQ*, *Confirm Order*).

   ![Purchase Orders list with two RFQs for the vendors Volt Trade SRL and Solar Distribution SRL, both with the quotation number as Source](static/description/en/03_lista_cdo_legate.png)

4. If no line of the quotation can be purchased, a message explains it and no RFQ is opened.

   ![Invalid Operation message on a quotation with only a service line: no eligible line for purchase](static/description/en/04_blocaj_fara_linii_eligibile.png)

5. Salespeople without purchase rights open the quotation normally, without the *Create RFQ* and
   *RFQs* buttons.

   ![The same quotation opened by a salesperson without purchase rights: no Create RFQ button and no RFQs smart button](static/description/en/05_oferta_fara_drepturi_achizitii.png)
