Adds totals and signatures at the end of the standard delivery slip:

- the total quantity, for each unit of measure;
- the total weight of the products;
- the number of packages;
- a block with *Handed over by* and *Received by*, each with name, date and signature to fill in by hand.

Before the validation the totals use the reserved quantities, after it the delivered ones. The weight is not
repeated when the *Delivery - Stock* module (`stock_delivery`) already prints it at the top of the document, and
the signature block is left out when the delivery was signed in Odoo.

Each of the four parts can be switched off in the Inventory settings, per company.

**Odoo Online**: the module contains no Python code. Besides Odoo.sh and on-premise installations, it can be
used on Odoo Online (Custom plan): download the zip, turn on the developer mode and load it from *Apps > Import Module*.
