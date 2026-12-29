## Setting the Default Delivery Address

1. Go to **Settings > Users & Companies > Users** and open the user. To find a portal user, remove
   the default filter from the search bar.
2. On the **Preferences** tab, below the email signature, choose the **Delivery Address**.

![User form of Ana Ionescu, Preferences tab: the Delivery Address field, highlighted, is set to Client Demo SRL, Magazin Iași](static/description/en/01_utilizator_adresa_implicita.png)

Only the contacts of the user's own company are proposed. Choose a contact of the type *Delivery*,
so that the customer sees it among the addresses at checkout.

![The open list of the Delivery Address field: Client Demo SRL and its contacts Ana Ionescu, Depozit Cluj and Magazin Iași](static/description/en/02_adrese_propuse.png)

## Ordering

The customer signs in, adds a product to the cart and goes to checkout. The default delivery address
is already selected. Another address can be chosen for the current order.

![Checkout page: Client Demo SRL, Magazin Iași is the selected card under Delivery address](static/description/en/03_finalizare_comanda.png)

The default address is set when the signed-in user creates the cart. A cart started before signing in
gets the standard Odoo address, and a cart that is already open is not changed.
