Enable **Storage Locations** in **Inventory > Configuration > Settings** (block
**Warehouse**); for receipts in packs, enable also **Units of Measure & Packagings**
(block **Products**). The shelves are internal locations under the warehouse stock
(e.g. `WH/Stock/Raft A1`) and the putaway rules (**Inventory > Configuration >
Putaway Rules**) send each product to its shelf.

1. **Set the shelf capacity.** In **Inventory > Configuration > Locations**, open the
   shelf and fill in **Max products (leaf)** in the **Capacity** group: the maximum
   quantity the shelf can hold, all products together, in the product unit of measure.
   Zero means no limit.

   ![Location form of Raft A1 with the Capacity group and Max products (leaf) set to 10](static/description/en/01_capacitate_raft.png)

2. **Optionally, search for a free shelf in the sublocations.** In **Settings >
   Technical > System Parameters** (developer mode), create the key
   `deltatech_putaway_strategy.search_sublocation` with the value `True`. When the
   location given by the putaway rule has sublocations, or the rule finds no shelf with
   room and the line stays on the receipt location (e.g. `WH/Stock`), the putaway first
   proposes a shelf under it that already holds the product and has room, then the
   first shelf, in alphabetical order, that has room. With
   `deltatech_putaway_strategy.prefer_existing_stock_location` set to `True`, the
   putaway proposes the shelf already holding free stock of the product, even outside
   the location given by the rule.

   ![System parameter form with the key deltatech_putaway_strategy.search_sublocation and the value True](static/description/en/02_parametru_cautare_sublocatii.png)

3. **Set the operation type options.** In **Inventory > Configuration > Operations
   Types**, tab **General**: **Avoid Putaway Rules** keeps the destination chosen by the
   operator, with no putaway rule applied (typically on internal transfers).

   ![Internal Transfers operation type with Avoid Putaway Rules checked](static/description/en/03_tip_operatie_fara_reguli_asezare.png)

   On delivery types only, **Avoid Root Location on Reservation** stops the delivery
   from reserving stock placed directly in its source location (e.g. `WH/Stock`);
   the shelves under it stay eligible.

   ![Delivery Orders operation type with Avoid Root Location on Reservation checked](static/description/en/04_tip_operatie_livrare_fara_radacina.png)

4. **Confirm the receipt.** In **Inventory > Operations > Transfers > Receipts**, open
   the receipt and click **Mark as To Do**. The receipt becomes **Ready** and the putaway
   picks the shelf for each line; click **Details** on the product line.

   ![Receipt WH/IN/00101 in the Ready state, 2 Pack of 6 of the hydraulic oil, with the Details button highlighted](static/description/en/05_receptie_baxuri_pregatita.png)

5. **Check the split on the shelves.** In **Detailed Operations**, the **Store To**
   column shows that no shelf gets more than its free room. Here the rule sends the oil
   to Raft A1, which holds 4 cans out of 10: there is room for one pack of 6 only, so
   the line is split into one pack on Raft A1 and one pack on Raft A2. A shelf that is
   full, or would be full with the quantity already planned for it, is not proposed at
   all.

   ![Detailed Operations of the receipt: one Pack of 6 stored to WH/Stock/Raft A1 and one to WH/Stock/Raft A2](static/description/en/06_receptie_impartita_pe_rafturi.png)

6. **Validation blocks an overfilled shelf.** If the operator sends a line to a shelf
   without room and clicks **Validate**, the transfer is blocked with an explicit error
   (here 4 cans on the shelf plus 8 received = 12, over the capacity of 10). Split the
   quantity in **Details** on several shelves, then validate again.

   ![Invalid Operation dialog: Location WH/Stock/Raft A1 is over capacity (12.0 > 10)](static/description/en/07_eroare_depasire_capacitate.png)

7. **Deliveries reserve from the shelves.** In **Inventory > Operations > Transfers >
   Deliveries**, open the delivery and click **Details**: with **Avoid Root Location on
   Reservation**, the **Pick From** column shows only shelves (here Raft A3), even if
   received goods not yet put away sit in `WH/Stock`.

   ![Detailed Operations of delivery WH/OUT/00101: 6 units picked from WH/Stock/Raft A3](static/description/en/08_livrare_rezervata_de_pe_raft.png)

**Capacity and occupancy figures.** Each location also computes **Max products**,
**Current quantity**, **Planned quantity** and **Occupancy** (current / max). They are
not shown in the views of this module; they are meant for reports or a warehouse map.
