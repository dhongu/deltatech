1. Go to *Point of Sale > Configuration > Settings*, pick the register in the *Point of Sale*
   field at the top and, in the *Product Stock* block, tick *Show the stock of the other shops*
   (it appears once *Show stock* is ticked). Leave *Shops* empty to use the warehouses of the
   other registers of the company, or choose the shops yourself; the warehouse of the register
   itself is never listed. Save, and reload the register page if a session is already open.

   ![Product Stock block of the Point of Sale settings: Show the stock of the other shops ticked and the Shops field left empty, with the hint The other points of sale](static/description/en/01_setari_alte_magazine.png)

2. Open the register. Products that the other shops have show a second, light blue figure on the
   badge: the total of the other shops (`+12`). A warehouse without a register, such as the
   central warehouse, is not counted unless it is chosen in *Shops*. The figures follow stock
   moves in any shop, live.

   ![Product cards with the stock here and, below it, the total of the other shops: the coffee shows 25 and +12, the chocolate 0 and +10; the filter buttons All products, In stock here and In other shops above the list](static/description/en/02_pos_badge_alte_magazine.png)

3. Use the buttons above the product list:
   - *In stock here* keeps the products this shop can sell right away;
   - *In other shops* keeps the products at least one other shop has, including those that are
     out of stock here;
   - tap the active button again, or *All products*, to take the filter off.

   Both filters leave out the products that do not track inventory.

   ![The In other shops filter active: only the coffee, the chocolate (none here, +10 elsewhere) and the honey remain](static/description/en/03_pos_filtru_alte_magazine.png)

4. To see the quantity per shop, open the product info: long press the product card, or select
   the order line and use *Info* in the actions (the ⋮ button). The *Inventory* section lists this
   shop first, then the other shops only, without the central warehouse.

   ![Product info of the coffee: the Inventory section lists Magazin Centru 25, Magazin Nord 10 and Magazin Sud 2 units available and forecasted, without the central warehouse](static/description/en/04_pos_info_stoc_magazine.png)

5. Without network, the same action opens a smaller popup with the quantity per shop, built from
   the figures loaded with the session; this shop comes first, in bold.

   ![Offline popup for the honey: Offline, the figures are the ones loaded with the session; Magazin Centru 3 Units in bold, Magazin Nord 0 Units, Magazin Sud 5 Units](static/description/en/05_pos_stoc_fara_conexiune.png)
