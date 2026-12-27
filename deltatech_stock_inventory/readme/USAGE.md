1. Create a new inventory document from the **Inventory** menu.
2. Configure inventory parameters (locations, products, etc.).
   Check *Lock Locations* to stop all the moves in and out of these locations, and of their children,
   while you count.

   ![Lock Locations on a new inventory document](static/description/en/02_new_document.png)

3. Start the inventory to generate lines based on current stock. If *Lock Locations* is checked, the
   lock starts now. A transfer, a delivery, a receipt, a scrap or a manufacturing order that moves
   stock in or out of the locations is refused, and the message names the inventory. The existing
   reservations stay.

   ![Delivery refused by the inventory in progress](static/description/en/16_locked_transfer.png)

4. Count products and update quantities in the system.
5. Use the **Check** function to verify the inventory.
6. Validate the inventory to create stock moves and update valuation. The lock is removed when the
   inventory is validated or cancelled. Then validate again the refused transfers.
7. Optionally, enable the display of manual location fields (Rack/Row/Shelf/Case) from settings if you are not using "putaway" rules.
8. View stock broken down by warehouse directly in the product Kanban view. The warehouses are
   listed alphabetically by name, or in the order of the Warehouses list when *Kanban stock by
   warehouse sequence* is checked in the settings.
9. Use barcode scanning for faster operation.
