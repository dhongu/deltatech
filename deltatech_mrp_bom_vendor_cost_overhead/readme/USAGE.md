The example uses a desk bill of materials on a demo company in RON.

1. Open the bill of materials. In the *Costs* tab, enter the overhead, the hourly rates and the duration.

![Costs tab of the desk bill of materials: Overhead 500.00, Utility consumption 12.00, Net Salary Rate 35.00, Salary Contributions 8.00 and Duration 00:15 hours](static/description/en/01_fila_costuri.png)

2. Press *Vendor Cost* and enter the *Batch Quantity*. *Include Overhead* is active by default. The costs get the *Overhead*, *Utilities* and *Salaries* lines.

![Cost dialog for 50 desks with Include Overhead ticked: Overhead, Utilities and Salaries lines, Batch Cost 10,262.50 lei and Unit Cost 205.25](static/description/en/02_cost_cu_regie.png)

3. Clear *Include Overhead* to see the cost of materials and operations only.

![The same dialog with Include Overhead cleared: only components and the assembly operation, Batch Cost 9,075.00 lei and Unit Cost 181.50](static/description/en/03_cost_fara_regie.png)

4. Open *Compare Quantities*. The fixed overhead is divided by more units, so the unit cost goes down faster.

![Compare Quantities tab with overhead: the unit cost goes down from 714.25 for 1 unit to 181.75 for 500 units](static/description/en/04_comparare_cu_regie.png)

If the hourly cost of the work center already includes salaries, utilities or overhead, do not enter them again in *Costs*:
both amounts are added.

The overhead is a fixed amount for each production. Utilities and salaries grow with the duration of the batch. Kits have no manufacturing order, so their amounts are not added.
