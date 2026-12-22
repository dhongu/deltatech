Stock Removal Location by Priority
===================================

This module introduces a priority-based stock removal strategy for Odoo warehouse locations. It gives inventory managers granular control over the order in which items are picked from different storage areas, ensuring optimal logistical flows and storage utilization.

Designed to work together with **deltatech_putaway_strategy**: putaway rules direct products to specific sub-locations at receipt, and this module uses those same rules to determine the removal order at picking time.

Key Features
============

1. **Priority-Based Picking Strategy**:
   - Adds a dedicated removal strategy called **Priority**, available on product categories and stock locations.
   - When stock is reserved, Odoo takes it from the highest priority locations first and moves to the next ones only if the quantity is not covered.

2. **Automatic Priority from Putaway Rules**:
   - The removal priority of each stock quant is derived from the putaway rules whose **Store to** location is the quant's location: the rule's sequence is the priority (the order of the rules in the list; first = picked first).
   - Rules are matched first by product, then by the product's own category (not its parent categories).
   - Locations without a matching rule get a configurable default priority (system parameter, default: 999), so they are emptied last.

3. **Always Up-to-Date Priorities**:
   - When a putaway rule is created, modified, archived, restored or deleted, the removal priority of all affected quants is automatically recalculated.
   - Changing the product category, the location type or the default priority parameter recalculates the affected quants as well.

4. **Excluded Locations Support**:
   - Locations passed by other modules in the reservation context are left out of stock gathering; **deltatech_putaway_strategy** uses this to avoid reserving from the root stock location.

5. **Optimized for Large Warehouses**:
   - Ideal for warehouses with preferred picking zones or multiple storage tiers.
   - Reduces picker travel time by ensuring stock is pulled from the most accessible locations first.
