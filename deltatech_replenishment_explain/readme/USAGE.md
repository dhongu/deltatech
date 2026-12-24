**Open the explanation**

Go to **Inventory → Operations → Replenishment**, tick the row of a reordering rule, open the
**Actions** menu and choose **Why this replenishment?**. The same action is available in any list
of reordering rules and as a button in the header of the reordering rule form. Tick only one row:
with several rows ticked, Odoo shows a message and asks you to select a single rule.

![Replenishment list with the VL-15 rule ticked and the Actions menu open on Why this replenishment?](static/description/en/01_reaprovizionare_actiune.png)

**Read the summary**

The dialog shows the product, location, warehouse and trigger, then **To order now** with the
quantity Odoo proposes. The chart below compares the forecast (blue) with Min and Max, shows the
quantity to order (orange) and a timeline from today to the lead horizon date.

![Why this replenishment? dialog: To order now 60.00 Units and the forecast / Min / Max chart with the horizon timeline](static/description/en/02_explicatie_sumar.png)

**Follow the computation**

- **1 · How the forecast was built**: On hand (now) + Scheduled receipts − Scheduled demand up to
  the lead horizon (± In progress for RFQs / MOs without stock moves yet) = Forecast.
- **2 · Why this quantity**: when the forecast is below Min, the rule orders up to max(Min, Max);
  the raw need is rounded up to the rule's **Multiple**, if any.

![Sections 1 and 2: on hand 8, receipts 6, demand 10, forecast 4; target 60, raw need 56, rounded to the 'Bax 6 buc' multiple: 60](static/description/en/03_explicatie_prognoza_cantitate.png)

- **3 · Lead time & horizon**: today plus each delay computed by Odoo (Time Horizon, Vendor Lead
  Time, Days to Purchase...) gives the **Lead horizon date**.
- **4 · Where it may lose**: the findings, coloured by severity.

![Sections 3 and 4: lead horizon date 12/24/2026; findings Demand beyond the horizon is invisible and Rounded up to a multiple](static/description/en/04_explicatie_orizont_riscuri.png)

| Finding | When it appears |
|---|---|
| No supply route / rule | No stock rule resolves for the product at this location |
| No vendor found | Buy route without a vendor: Odoo adds 365 days to the lead time |
| Demand beyond the horizon is invisible | Demand is scheduled after the lead horizon date and is not in the forecast |
| Potential stockout despite no order | The forecast is at or above Min, but the rule has a deadline |
| Rounded up to a multiple | The Multiple increased the quantity over the raw need |
| Manual quantity override | A manual To Order quantity replaces the computed one |
| Snoozed | The rule is snoozed until a future date |

**Check the documents**

**Open Forecast Report** opens the standard forecast report of the product for the rule's
warehouse, with the receipts and deliveries behind the numbers. Its **Forecasted** total covers
the whole period, so it can differ from the forecast up to the lead horizon.

![Forecast report of VL-15: On Hand 8, incoming 6, outgoing 25, forecasted -11, with the receipt and the deliveries](static/description/en/05_raport_prognoza.png)

**Product without a vendor**

For a product on the Buy route without a vendor, section 3 shows **No Vendor Found + 365 day(s)**
and section 4 the red **No vendor found** finding. Set a vendor on the product to fix it.

![Explanation for TR-25: No Vendor Found + 365 day(s), lead horizon one year away and the No vendor found finding](static/description/en/06_explicatie_fara_furnizor.png)

**From the reordering rule form**

The **Why this replenishment?** button in the form header opens the same dialog.

![Reordering rule form with the Why this replenishment? button highlighted in the header](static/description/en/07_regula_buton_explicatie.png)

The dialog is read-only: it changes nothing on the rule and creates no orders.
