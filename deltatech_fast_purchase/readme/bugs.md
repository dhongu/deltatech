# Known bugs

Review date: 2026-10-03. Target version: Odoo 19.

### Additional review limitations — 2026-10-03

Integrated source review traced receipt/refund/replenishment and fast-purchase callers through current native Odoo contracts. Isolated actual-method checks: audit_coverage/reproductions/purchase_return_contracts.py. Database stock/valuation/accounting workflows were not executed; no fixes applied. The refund helper balance overwrite remains an unconfirmed candidate because native tax synchronization may repair it. Fast Purchase and Invoice Receipt define independent non-super receipt_to_stock implementations, so their combined method resolution requires an installed-module integration check.
