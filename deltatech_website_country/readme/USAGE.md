The module has no settings of its own. It works on the address form of the website: the **Address**
step of the checkout and the address forms of the customer portal.

**1. Check the country of the website's company**

In **Settings → Users & Companies → Companies**, open the company of the website and check that its
country is set.

![Company form of Demo Magazin SRL, General Information tab: the country Romania highlighted in the address](static/description/en/01_tara_companiei.png)

**2. The address form opens with the country selected**

A customer without a country reaches the **Address** step: **Country** already shows the country of the
website's company, and the **State / Province** list contains its states.

![Address step of the checkout, Edit address form: Country already set to Romania and, next to it, the State / Province list, both highlighted](static/description/en/02_tara_preselectata.png)

**3. The customer picks the state directly**

There is no need to choose the country again. For an address in another country, the customer changes
**Country** and the states are reloaded, as in standard Odoo.

![The same form filled in: Cluj-Napoca, zip code 400001, country Romania and the state Cluj highlighted](static/description/en/03_judet_ales.png)

The country of the address always comes first, and a new address takes the country of the customer. An
existing address without a country gets the one of the website's company. For a visitor without an account,
the country detected from the IP address, when available, is used before the one of the company.
