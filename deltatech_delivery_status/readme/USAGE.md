## Postpone the delivery until the payment is confirmed

Go to **Sales → Configuration → Online Payments → Payment Providers** (administrators), open the
provider (e.g. **Wire Transfer**) and tick **Postponed Delivery**. When an order is confirmed while
its last transaction is through this provider and not done yet, its deliveries are postponed; when the
payment is confirmed, they are released automatically. An order already paid at confirmation is not
postponed.

![Payment provider Wire Transfer with the Postponed Delivery checkbox ticked and highlighted](static/description/en/01_furnizor_plata_livrare_amanata.png)

Optionally, on **Sales → Configuration → Sales Teams**, tick **Postpone delivery for transfer
payment**: the orders of the team confirmed with a pending wire transfer payment get their
deliveries postponed too. These are released manually, with **Release**, unless the provider also
has **Postponed Delivery**.

![Sales team with the Postpone delivery for transfer payment checkbox ticked and highlighted](static/description/en/02_echipa_vanzari_transfer_bancar.png)

## Postpone or release the delivery of an order

On a confirmed order with a delivery (**Sales → Orders → Orders**), **Postpone** marks all its open
deliveries as postponed; **Release** takes the mark off. The buttons are shown to the users with the
**Inventory / User** role. From the list, the **Actions → Postpone Delivery** and **Actions →
Release Delivery** menu entries do the same for several orders at once; they need the same role.

![Confirmed order with the Postpone button highlighted](static/description/en/03_comanda_buton_amana.png)

![The same order after Postpone: the Release button and the Delivery smart button are highlighted](static/description/en/04_comanda_livrare_amanata.png)

A postponed delivery has the **Postponed** ribbon, shows **Waiting Another Operation** instead of
**Ready** and cannot be validated. The **Available State** field shows how much of it is reserved:
**Available**, **Partially available** or **Unavailable**.

![Postponed delivery with the Postponed checkbox, the Available State Partially available and the status Waiting Another Operation](static/description/en/05_livrare_amanata_disponibilitate.png)

## Find the orders with a postponed delivery

In the list of orders, apply the **Postponed delivery** filter.

![Sales orders filtered on Postponed delivery](static/description/en/06_lista_comenzi_livrare_amanata.png)

An order confirmed with a pending wire transfer payment shows **Release** without anyone pressing
**Postpone**. Once the payment is confirmed, a provider with **Postponed Delivery** releases it: the
delivery is **Ready** again and the change is logged in the chatter. The automatic release takes the
mark off all the deliveries of the order, the manually postponed ones included.

![Order confirmed with a pending wire transfer payment, with the Release button highlighted](static/description/en/07_comanda_plata_in_asteptare.png)

![Delivery released when the payment was confirmed: Postponed unticked and status Ready](static/description/en/08_livrare_eliberata_la_plata.png)

## Availability and delivery state

The list of deliveries has the **Available State** column and the **Available**, **Partially
available** and **Unavailable** filters.

![Deliveries list with the Available State column highlighted](static/description/en/09_lista_livrari_disponibilitate.png)

Once a delivery is **Done**, the **Delivery State** field keeps the parcel's journey at the carrier:
Draft, Ready in warehouse, Pre advice, In Transit, In Carrier Warehouse, In delivery, Delivered or
Refused. This module does not update it: a carrier integration (or the user) does. Validating the
delivery does not set it to Delivered.

![Done delivery with the Delivery State In Transit highlighted](static/description/en/10_livrare_stare_livrare.png)
