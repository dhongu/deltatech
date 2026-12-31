## Choosing the Users of a Warehouse

The **Users** tab is shown in developer mode, on the warehouse form of a database with at least
two warehouses or with *Multi-Step Routes* enabled.

1. Activate the developer mode.
2. Go to *Inventory > Configuration > Warehouses* and open the warehouse.
3. Open the **Users** tab and, with **Add User**, pick the internal users allowed to validate the
   transfers of this warehouse. Add the inventory administrators too if they have to validate:
   the check applies to every user.
4. Save the warehouse.

![Depozit central warehouse in developer mode: the highlighted Users tab lists Administrator and Ana Ionescu, with the Add User button](static/description/en/01_depozit_tab_utilizatori.png)

A warehouse with an empty **Users** list is not restricted.

## Validating Transfers

The warehouse of a transfer is the warehouse of its operation type. When a user who is not in the
list clicks **Validate**, the validation is refused with an **Access Error** and the transfer
stays unchanged.

![Delivery of Depozit central opened by Mihai Pop, who is not in the list: the Access Error dialog says the user has no access to the Depozit central warehouse](static/description/en/02_validare_refuzata.png)

A user from the list validates the transfer as usual.

![The same kind of delivery validated by Ana Ionescu, who is in the list: the highlighted status bar shows Done](static/description/en/03_validare_permisa.png)

Only the validation is restricted: the other users can still see, create, edit, confirm and
cancel the transfers of the warehouse. Stock moves done without the **Validate** button of a
transfer (Point of Sale sessions, manufacturing orders, scrap, inventory adjustments) are not
checked.
