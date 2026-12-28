# Deltatech Stock Inventory

## Overview

The Deltatech Stock Inventory module restores and enhances the stock.inventory functionality in Odoo, providing
additional features for better inventory management and stock valuation control.

## Features

- **Legacy Inventory System**: Restores the functionality of the old stock.inventory model, which was removed in newer
  Odoo versions.
- **Enhanced Stock Valuation**:
  - Displays columns with the stock price in inventory views.
  - Values the surplus of a count at the price of the inventory line, without revaluing the existing stock.
- **Valuation snapshot on the inventory line** (restricted to *Inventory / Administrator*):
  - **Unit Value** — the unit valuation cost snapshotted when the line is generated (stock value of
    the matching quants over their quantity, falling back to the product cost). It is refreshed by
    the *Refresh quantity* button and, unlike *Price*, it is never edited by the operator.
  - **Theoretical Value** / **Counted Value** / **Difference Value** — the value of the on hand
    quantity, of the counted quantity and of the difference, so the money impact of the count is
    visible **before** validation, not only after it.
  - **Posted Value** — the value actually posted by the inventory move of that line, filled in at
    validation. It can differ from the estimate for FIFO products, where the outgoing move is valued
    on the consumed layers.
  - The same four totals are summed on the inventory document, and the inventory move now carries an
    **Inventory Line** link, so a stock move can be traced back to the counted line.
- **Multi-Warehouse Stock Visibility**:
  - Displays stock broken down by warehouse codes directly in the product Kanban view.
  - Configuration option per warehouse to display total stock or only from the main location.
- **Manual Location Control**:
  - Adds fields for Rack, Row, Shelf, and Case on products and inventory lines.
  - Fields can be activated/deactivated from inventory settings.
- **Security Controls**:
  - Adds the "Can update quantities" security group to restrict who can modify inventory quantities.
- **Inventory Price Update**:
  - When the system parameter "stock.use_inventory_price" is True (the default), the surplus found on FIFO and average
    cost products enters the stock at the price of the inventory line; the average cost is recomputed as a weighted
    average and the existing stock is not revalued. On standard cost products, the line price becomes the standard
    cost only for a product that has no valued stock yet.
- **Inventory Archiving**:
  - Option to archive old stock valuation layers (SVL) and create new ones based on inventory counts.
  - Supports compatibility with Romanian accounting modules (l10n_ro).
- **Barcode Support**:
  - Integrated barcode scanning functionality for faster inventory operations.
  - Supports scanning products and lot/serial numbers.
- **Enhanced Reporting**:
  - Built-in inventory reports.
  - Detailed views of inventory adjustments.
- **Location Lock During the Count**:
  - Option *Lock Locations* on the inventory document, off by default. While the inventory is in progress, the
    moves in and out of its locations and of their children are refused, with a message that names the inventory.
  - Validating or cancelling the inventory removes the lock.
- **Blind Count**:
  - Option *Blind Count* on the inventory document, off by default. The users who count do not see the on hand
    quantity and the difference on the inventory, and the printed count sheet does not show them either.
  - *Finish Count* freezes the counted quantities, so that the differences are checked before the validation.
- **Inventory Management Functions**:
  - Filtering by location, rack, or product.
  - Marking inventory lines as "OK" for verification.
  - Creating new inventories from unverified lines.
  - Pre-filling counted quantities with current stock or zero.
  - Including exhausted products (with zero quantity).

## Configuration

- Set the system parameter "stock.use_inventory_price" to False if the price of the inventory lines must be ignored.
- Enable "Show manual location fields" in Settings -> Inventory to use manual location fields.
- The "Can update quantities" security group must be assigned to users who need to update inventory quantities.

## Technical Details

The module implements:

- Complete reimplementation of the stock.inventory model.
- Integration with stock valuation layers (SVL) for proper accounting.
- Custom views for enhanced inventory operations.
- Barcode scanning capabilities for mobile inventory.
- Compatibility with Odoo 19 and Romanian accounting modules.
