Adds the costs from the *Costs* tab of the bill of materials (`deltatech_mrp_cost`) to the *Cost at Vendor Prices*:

- **Overhead**: a fixed amount for each production, also for the subassemblies calculated from their own bill of materials.
- **Utilities and salaries**: the hourly rates multiplied by the duration for the batch quantity.

The amounts are the same as on a manufacturing order for that quantity. *Include Overhead* is active by default and can be turned off. Kits have no manufacturing order, so their amounts are not added.

It is installed automatically when both modules are installed.
