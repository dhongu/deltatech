Set this up once per company, ideally together with the customer: choosing the policy is a commercial decision, not a technical detail.

**Step 1 — Choose the policy**

Go to **Settings → Sales → Pricing → Selling below cost**. Pick one of:

- **Block the sale** (default): an existing line cannot be changed to a price below cost. A new order below cost is saved as a quotation, but a user outside the exception groups cannot confirm it. The check uses the cost of the quotation, so an order can be confirmed below cost if the cost went up after the line was entered. To check against the cost of today, use Step 4; Step 3 alone does it only for products at FIFO or average cost, because at standard cost the line keeps the cost of the quotation.
- **Warn only**: the line is flagged and the order can still be confirmed.
- **No check**: nothing is flagged or blocked.

**Step 2 — Set the margin limit (%)**

In the same place. **0** flags only negative margins; a negative value (for example -10) tolerates a loss up to that percentage; a positive value (for example 5) also flags thin margins that are still profitable.

**Step 3 — Optional: check on confirmation only**

On the **Block the sale** policy you can tick **Check margin on confirmation only**. Salespeople can then prepare a quotation freely, and the check runs when the order is confirmed.

![Selling below cost policy and margin limit in Settings → Sales → Pricing](https://apps.odoocdn.com/apps/assets/20.0/deltatech_sale_margin/sale_margin_policy_settings.png)

**Step 4 — Optional: today's cost on undelivered lines**

By default the cost of a quotation stays the one of the day the line was added. Tick **Today's cost on undelivered lines**, in **Settings → Sales → Pricing**, to make it follow the cost of the product:

- when the order is confirmed; on the **Block the sale** policy the price is then checked against the new cost;
- with the **Update Cost** button on the order, for the users who can see the cost;
- every day, through the scheduled action *Sale: update the cost of the undelivered lines*. It is installed inactive: activate it in **Settings → Technical → Automation → Scheduled Actions** (developer mode).

The scheduled action updates the quotations of the last 90 days and the confirmed orders of the last 365 days. Change the limits under the same setting; 0 leaves out that kind of document.

Lines entirely delivered or entirely invoiced are not touched. A cost typed by hand, after the setting is on, is kept until the delivery; the **Update Cost** button or a change of product, unit or currency replaces it.

**Step 5 — Repeat for every company**

The policy and the cost setting are stored per company. A newly created company starts on **Block the sale**.

**Step 6 — Check user groups**

- *Show purchase price on sale order lines and customer invoice*: users without it do not see cost and margin on the order and invoice forms, nor the **Profit Analysis** report. The columns are hidden on the screen only: these users can still read the figures through an export, the API or the margin measure in Sales Analysis. Keep regular salespeople out of this group. The Sales administrators also see the report and can recompute the cost.
- *Sell below the purchase price* and *Sell below margin limit*: members can go past the block (a note remains in the chatter).
- *No change price on sale order*: price and discount become read-only.

**Step 7 — Fill in the purchase cost on products**

Without a cost (or with cost 0) there is nothing to compare and no warning is shown.
