Orders received in full and billed at once should not need three separate steps. This module adds purchase order buttons that confirm, receive and bill in one click.

- **One-click flow**: After a prompt, the *Confirm, Receipt and Bill* button on a request for quotation (draft or sent), or *Receipt and Bill* on a confirmed order, confirms the order if needed, receives it and creates and opens the vendor bill in draft.
- **Safe stop**: The action stops with a message, without receiving or billing, when the order still needs a manager's approval, when a receipt cannot be validated, or when the order has nothing left to bill.
- **Automatic receipt**: Each ready receipt is validated with the ordered quantities; if the configuration creates a stock valuation entry at receipt, it is dated with the order date. Its source document becomes the order's vendor reference, or the order name, and its notice mark is cleared. A waiting receipt is reserved first; if that fails, the action stops with *The stock transfer cannot be validated!*
- **Receipt Notice**: The *Receipt Notice* button on a confirmed order sets the notice mark on its ready receipts and opens the order's receipts, without validating anything.
- **Invoice from receipt**: A done receipt of a purchase order shows an *Invoice* button, which opens the vendor bills of the order and passes the notice mark on.

The module depends on `purchase_stock` and `stock`; the order buttons are for internal users. The notice mark is only stored and passed on.
