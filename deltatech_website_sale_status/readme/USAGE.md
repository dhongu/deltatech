## Choosing the Level of Detail

1. Go to **Sales > Configuration > Settings** and scroll to the **Invoicing** section.
2. Tick **Detailed order stage** (off by default) and click **Save**.

Off, an order is **Delivered** when its transfers are validated. On, a website quotation sent to
the customer is **Placed** and, after validation, the stage follows the courier status of the
parcel (**Pre advice**, **In Delivery**) until the courier delivers it.

![Sales settings, Invoicing section: the Detailed order stage option ticked and highlighted next to Invoicing Policy, described as Placed website quotations and a stage that follows the courier status](static/description/en/01_setari_etapa_detaliata.png)

## Following Orders by Stage

1. Open **Sales > Orders > Orders**. The **Stage** column shows a coloured badge for each order,
   after **Invoice Status**.
2. Open the filter menu of the search bar and use **Placed**, **In process** or **To Be Delivery**
   to list the orders in that stage.

![Sales Orders list with the Stage column: orders shown as To Be Delivery, Delivered, In Delivery and Waiting availability](static/description/en/02_lista_comenzi.png)

![Filter menu of the Sales Orders list with the Placed, In process and To Be Delivery filters highlighted](static/description/en/03_filtre_etapa.png)

3. Open an order. The **Stage** shows on the form under **Payment Terms**. It is recomputed by itself
   when the order is confirmed, when a transfer is validated and when the parcel status changes.

![Sales order form: the Stage field highlighted under Payment Terms, showing To Be Delivery for a confirmed order with goods in stock](static/description/en/04_comanda_etapa.png)

## Unpaid Orders

Open **Website > eCommerce > Orders > Unpaid Orders** to see the website quotations sent and the confirmed
website orders that are not fully paid, with their stage.

![Unpaid Orders list: a sent quotation with the Placed stage and a sales order with the To Be Delivery stage, both from the website](static/description/en/05_comenzi_neplatite.png)

## Customer Portal

The customer opens **My Account > Sales Orders** on the website. The list shows the stage as a badge
in the **Status** column and can be filtered by **Open Orders**, **Closed Orders** or by stage (Placed, In Process, Waiting availability, Postponed, To Be Delivery, In Delivery, Delivered, Canceled),
and sorted by **Order Stage**.

![Customer portal Sales Orders list: three orders with the To Be Delivery, Waiting availability and Delivered badges in the Status column](static/description/en/06_portal_comenzi.png)
