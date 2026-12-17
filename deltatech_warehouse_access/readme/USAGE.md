## Choosing the Users of a Warehouse

The **Users** field is shown on the warehouse form to inventory administrators
(*Inventory / Administrator*).

1. Go to *Inventory > Configuration > Warehouses* and open the warehouse.
2. In the **Users** field, under **Short Name**, pick the internal users allowed to validate the
   transfers of this warehouse. Add the inventory administrators too if they have to validate:
   the check applies to every user.
3. Save the warehouse.

![Depozit central warehouse: the highlighted Users field lists Administrator and Ana Ionescu](static/description/en/01_depozit_tab_utilizatori.png)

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
