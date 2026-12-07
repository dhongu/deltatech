Shipping documents such as CMRs, certificates of origin or signed delivery notes are
often attached to a different record than the one the user has open: the CMR on the
delivery, the certificate on the purchase order, the vendor's PDF on the bill. This
module shows, from any document in the flow, the files attached to the related
documents as well.

**Documents smart button**: a **Documents** button is added to the form of the sales
order, the purchase order, the transfer and the invoice or bill. It shows the number of
attachments found along the flow and opens them in a kanban, list or form view.

**Attachments collected along the flow**:

- *Sales order*: its own attachments, those of its transfers and those of its invoices.
- *Purchase order*: its own attachments, those of its receipts and those of its bills.
- *Transfer*: its own attachments, those of the related sales or purchase order and
  those of the order's invoices or bills.
- *Invoice or bill*: its own attachments and those of the sales and purchase orders
  linked to its lines, together with their transfers. For other journal entries only
  the entry's own attachments are counted.

**Original Bills for bills without a main attachment**: the standard **Print →
Original Bills** report prints the vendor's document set as the bill's main attachment.
When the bill has no printable main attachment, the report takes a PDF or image found along the flow: first the
bill's own files, then those of its purchase orders, then those of its receipts, the
newest first. XML and other files that cannot be printed are skipped, as are files the
company's own users sent by message (such as the purchase order mailed to the vendor). The
report is offered in the Print menu when the bill has a main attachment or when such a
document is found along the flow; on a selection of more than 20 bills it is offered
without this check, to keep the menu fast.

**New files on the right document**: an attachment created from the view opened by
the button is linked by default to the document the button was clicked on.

**Download button**: the attachment kanban card gets a **Download** button. Files with
the `.zplpdf` extension are downloaded as raw data, for label printers.

The module adds no menu and needs no configuration.
