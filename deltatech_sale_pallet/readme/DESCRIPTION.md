Adds the pallets required by the goods to the quotations and sales orders, automatically.

Features:

- on the product, set the **Pallet Product** (the product that represents the pallet, sold at its
  own price) and the **Pallet Qty Min** (the quantity that fills one pallet); the computed
  **Pallet Price** shows the price of a full pallet: the pallet quantity at the product sales price
  plus the pallet sales price
- when the order lines change, the pallet line is added or updated with the number of **full
  pallets** (rounded down, counted on each line and summed for the lines that share the same
  pallet); below one full pallet no pallet is added
- removing the last product that needs a pallet also removes the pallet line added automatically
  for it (on a confirmed order its quantity is set to 0); pallet lines added by hand are kept
- on customer invoices, the **Show pallets status** button opens the sales analysis of the
  customer's pallets (products of the categories marked **Pallet**): quantities delivered and
  invoiced, by unit price

The quantity is compared to the pallet quantity as entered on the line, without unit of measure
conversion. Pallets are computed in the order form; for the eCommerce cart, install
`deltatech_sale_pallet_website`.
