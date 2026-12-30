The example uses a desk with four components and one assembly operation, on a demo company in RON.

1. Enter the price breaks of each component in the *Purchase* tab of the product: vendor, minimum quantity and price.

![Purchase tab of a table leg with three price breaks from one vendor: 22.00 from 1 unit, 19.00 from 100 and 17.00 from 400](static/description/en/01_preturi_furnizor.png)

2. Open the bill of materials and press *Vendor Cost*. On a narrow screen, the button is in the *More* menu.

![Bill of materials of a desk with four components and the Vendor Cost button highlighted at the top](static/description/en/02_lista_de_materiale.png)

3. Choose the *Batch Quantity*, the variant, the *Date* of the prices and how the *Subassemblies* are priced. The costs are recalculated at each change.
4. Read the warnings. They list the components without a vendor price and the quantities below the vendor minimum.
5. Read the *Batch Cost* and the *Unit Cost*. In *Costs*, check the vendor, the price and the *Price Source* of each component.

![Cost dialog for 50 desks: Batch Cost 9,075.00 lei, Unit Cost 181.50, one component without a vendor price and one below the vendor minimum](static/description/en/03_cost_lot.png)

6. In *Compare Quantities*, change, add or remove quantities. *Price Changes* lists the components bought at another vendor price than for the previous quantity.

![Compare Quantities tab from 1 to 500 units: the unit cost goes down from 200.50 to 167.00 and Price Changes lists the components with a new price](static/description/en/04_comparare_cantitati.png)

7. To keep the result, press *Set as Cost Price* and confirm with *Ok*. The change revalues the existing stock.

![Confirmation dialog: the cost is an estimate and the change revalues the existing stock, with the Ok and Discard buttons](static/description/en/05_confirmare_pret_cost.png)

The unit cost is written on the product.

![Product form after the confirmation: the Cost field shows 181.50 lei](static/description/en/06_pret_cost_produs.png)

Use *Set as Cost Price* for products valued at standard cost. With average cost, the estimate replaces the real average
cost of the stock. With FIFO, only the *Cost* field changes; the stock is not revalued.

*Set as Cost Price* is an estimate. The button is visible to manufacturing administrators who can change products, and not for products valued by FIFO with automatic valuation.

For a product without any vendor in the *Purchase* tab, the price of its last confirmed purchase is used.

The quantity needed is not increased to the vendor minimum: the cost is the needed quantity multiplied by the first price.
