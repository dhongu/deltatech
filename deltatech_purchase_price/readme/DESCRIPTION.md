- Features:

  - Update purchase price after receipt

  - - Depends on system parameters:

      - _purchase.update_standard_price_ - If set to True, the product's standard_price will be overwritten
      - _purchase.update_product_price_ - if set to False, the receipt does not modify the vendor price (it may still be
        updated by _purchase.force_price_at_validation_), if set to True, at receipt the price and discount of the order vendor line (without a minimum quantity above 1 and
        without a validity period) are replaced with the price before discount and the discount of the purchase
        order line; nothing is written for a 100% discount
      - _purchase.add_supplier_to_product_ - if set to True, the supplier and the price will be automatically added to
        the supplier info of the product, if set to False, the supplier is not added to the product (existing vendor
        lines may still be updated by the other options)
      - _purchase.force_price_at_validation_ - if set to True, the price and discount of the vendor line that applies
        to the document line are also updated when the purchase order is confirmed and when the vendor bill is posted
      - _purchase.update_list_price_ - if set to True, the list price will be updated according to trade markup value.
        If set to False, the list price will not be updated.
      - _sale.list_price_round_ - decimal number to which the list price is rounded

  - - New fields added in product template:

      - last_purchase_price - last purchase price. It's updated at receipt validation
      - trade_markup - trade markup for the product. It can be updated with a wizard (Action-\>Set trade markup)

  - - New feature:

      - if trade_markup **is set** for a product, at reception the sale price will be computed from last_purchase_price
        and trade_markup
