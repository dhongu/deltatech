The module needs no configuration: the **Documents** button appears on sales orders, purchase
orders, transfers and invoices or bills as soon as it is installed.

**See the documents of the whole flow**

1. Open a purchase order (**Purchase → Orders → Purchase Orders**). The **Documents** button counts
   the files attached to the order, its receipts and its bills.

   ![Purchase order P00001 of vendor Ambalaje Carpați SRL with the Documents button highlighted, showing 3 documents](static/description/en/01_comanda_achizitie_documente.png)

2. Open the receipt of the order (**Inventory → Operations → Transfers → Receipts**): the same
   button shows the files of the receipt, the purchase order and its bills.

   ![Receipt WH/IN/00001 in Done state with source document P00001 and the Documents button highlighted, showing 3 documents](static/description/en/02_receptie_documente.png)

3. Open the vendor bill (**Invoicing → Vendors → Bills**): the button gathers the files of the bill,
   of the purchase orders linked to its lines and of their receipts. Sales orders, deliveries and
   customer invoices work the same way.

   ![Posted vendor bill BILL/2026/12/0001 with reference FZ 1043 and the Documents button highlighted, showing 3 documents](static/description/en/03_factura_furnizor_documente.png)

4. Click **Documents**. The attachments open in a kanban, list or form view, each card with a
   **Download** button. A file added from this view is attached to the document you started from.
   Files with the `.zplpdf` extension are downloaded as raw data, for label printers.

   ![Attachments opened from the bill: eFactura_FZ1043.xml, CMR_55871.pdf and Factura_FZ1043.pdf, each with the Download button highlighted](static/description/en/04_documente_din_flux.png)

**Print the original bill when the bill has no main attachment**

5. On the vendor bill, open the ⚙ menu → **Print** → **Original Bills**. The option is shown when
   the bill has a main attachment, or when a PDF or image is found along the flow.

   ![The bill's gear menu open on Print, with Invoice PDF, Original Bills and PDF without Payment; Original Bills is highlighted](static/description/en/05_meniu_facturi_originale.png)

6. The vendor's document is printed with a banner naming the record it comes from. Without a printable
   main attachment, only PDF files and images are taken: first the bill's own files, then those of its
   purchase orders, then those of its receipts, the newest first. XML files such as e-Factura are
   skipped, and so are files your own users sent by message, such as the purchase order mailed to
   the vendor with **Send PO**. When several bills are printed together, each bill gets its own
   document.

   ![Original Bills PDF: the vendor's invoice FZ 1043 with the P00001 (FZ 1043) banner in the top right corner, taken from the purchase order](static/description/en/06_facturi_originale_pdf.png)
