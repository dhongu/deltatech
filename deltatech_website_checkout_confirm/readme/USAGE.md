The module has no settings. It works with the payment providers and the quotation settings of Odoo.

**Step 1 — Check the payment provider**

Go to *Website > Configuration > eCommerce > Payment Providers* and open *Wire Transfer*. Set the state to *Enabled* and
publish the provider.

![The Wire Transfer provider, with the state Enabled and the button Published](static/description/en/01_transfer_bancar.png)

**Step 2 — The customer places the order**

The customer selects *Wire Transfer* on the payment page of the webshop, then selects *Pay now*.

![The payment page of the webshop, with Wire Transfer selected and the button Pay now](static/description/en/02_plata.png)

The confirmation page opens. At this moment Odoo confirms the order, although the money has not arrived.

![The confirmation page of the webshop, with the order number and the payment reference](static/description/en/03_pagina_confirmare.png)

**Step 3 — Process the order**

Go to *Website > eCommerce > Orders > Orders*. The list shows the confirmed orders of the webshop.

![The list of webshop orders, with the filters Confirmed and From Website](static/description/en/04_lista_comenzi.png)

Open the order. It is a sales order. If the *Inventory* app is installed and the product is a good, the delivery exists.

![The sales order, with the button Delivery and the state Sales Order](static/description/en/05_comanda_de_vanzare.png)

**Orders that stay quotations**

The confirmation page does not confirm the order when:

- the order has no payment transaction;
- the online payment is not finished: its transaction is neither confirmed nor authorized;
- the quotation requires online payment and the transactions cover less than its prepayment percentage;
- the order needs an online signature;
- one transaction pays several orders;
- another module asks to keep the quotation, for example until the customer confirms a cash on delivery order.
