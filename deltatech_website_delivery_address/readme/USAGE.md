**1. Choose the default delivery address of the user**

In **Settings → Users & Companies → Users**, open the website user (remove the internal users filter if
a portal user is not listed) and go to the **Preferences** tab. In **Delivery Address**, choose the
address. Only the user's own company and its contacts are proposed. Choose an address of type
**Delivery**, with its e-mail, phone and address filled in: checkout does not list colleagues or invoice
addresses under **Delivery address**. Addresses set before version
19.0.1.0.4 are not changed.

![User form of the external user Andrei Ionescu, Preferences tab: the Delivery Address field highlighted, with the open list proposing only the company Construct Demo SRL and its contacts](static/description/en/01_adresa_implicita.png)

**2. The address is already selected at checkout**

The customer logs in, adds products to a new cart and reaches the **Address** step: the card of the
default address is selected under **Delivery address**. The customer can still pick another card for
this order.

![Address step of the checkout: under Delivery address, the card Construct Demo SRL, Șantier Iași selected and highlighted, above two other addresses of the company](static/description/en/02_adresa_preselectata.png)

The default address is applied when the cart is created: a cart already open, or started before
logging in, does not take it.
Visitors without an account are not affected.
