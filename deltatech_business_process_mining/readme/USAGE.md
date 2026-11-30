**Configure the process** (a **Business Admin** user; details in the configuration section)

1. Open **Business process → Business process → Business process**, choose the process (e.g.
   *Order to Cash (process mining)*, imported from the process library) and open the **Process
   Mining** tab. Set the **Case Model**, an optional **Case Domain** and the **End Activities**.

   ![Process Mining tab: Case Model Sales Order, Case Domain and End Activities Order Cancelled and Invoice Paid highlighted](static/description/en/01_proces_configurare.png)

2. In the same tab, check the **Reference Flow** (one transaction per step, **Optional** and
   **Parallel Group** columns), the **Attributes** and the **SLAs**.

   ![Reference flow with optional steps and the parallel group fulfil, attributes and SLAs](static/description/en/02_flux_referinta.png)

3. On each transaction (**Business process → Configuration → Transactions**), add the **Event
   Rules**: source model, rule type, field, new value and link to case.

   ![Transaction Order Confirmed with its event rule: Sales Order, tracked field changed, Status, new value sale](static/description/en/03_tranzactie_reguli.png)

4. Press **Test Rules**: each rule shows how many events it would produce.

   ![Event rules with their link to case and the number of test events](static/description/en/04_test_reguli.png)

5. Press **Extract Events**. The smart buttons show the cases, variants and events, and the
   extraction log is shown under the fields. Tick **Hourly Incremental Update** to keep the data
   up to date; **Update (Incremental)** adds only the new events and **Reset Data** deletes the
   cases, events and variants of this process only.

   ![Process after the extraction: smart buttons Cases, Variants and Events, extraction log and Hourly Incremental Update](static/description/en/05_extragere.png)

**Read the cases**

6. **Business process → Process Mining → Cases** lists one case per document, with start, last
   event, days, last activity, responsible, conformance, SLA breach and status.

   ![Cases list with start, last event, days, last activity, responsible, Conformant, SLA Breached and status](static/description/en/06_cazuri.png)

7. A case shows its events in time order, each with its source document (order, transfer,
   invoice); **Open Document** opens the sales order. An invoice created before the delivery stays
   conformant when both steps are in the same parallel group.

   ![Closed conformant case: events from Quotation Created to Invoice Paid with their source documents](static/description/en/07_caz_evenimente.png)

8. The **Deviations** tab lists what differs from the reference flow: skipped activity, wrong
   order, rework loop, unexpected end.

   ![Case of an order cancelled and confirmed again: rework loop on Order Confirmed and Delivery Created](static/description/en/08_caz_abateri.png)

**Explore the process**

9. Open **Business process → Process Mining → Process Explorer** and choose the process. Read the
   KPIs: cases, median and average throughput, conformance, SLA breaches and rework rate.
   **Process Map**: switch between *Frequency* and *Median duration*; move the *Show top* slider to
   hide rare paths. Red edges are slow transitions.

   ![Process Explorer: filters, KPIs and the process map by frequency, from Start to End](static/description/en/09_explorer_harta.png)

10. **Variants**: the distinct paths with cases, share and duration. Click a variant to see only
    its cases on the map and in the KPIs; click again to remove the filter.

    ![Variants tab: distinct paths with cases, share, median and average](static/description/en/10_explorer_variante.png)

    ![Process map filtered on the most frequent variant](static/description/en/11_explorer_varianta_filtru.png)

11. **Bottlenecks**: the first rows are the transitions where cases wait the most; the *Top
    driver* column names the attribute value that slows them down.

    ![Bottlenecks tab: transitions by total waiting time, with median, P90 and top driver](static/description/en/12_explorer_blocaje.png)

12. **Conformance**: *View cases* opens the cases with a given deviation type; click a deviation in
    the right list to see its cases.

    ![Conformance tab: deviation types with cases and share, reference flow and most frequent deviations](static/description/en/13_explorer_conformitate.png)

13. **SLA**: limits, measured and breached cases, breaches per week and the breached cases with
    their responsible; *View cases* opens them, a click on a row opens the case.

    ![SLA tab: three SLAs, breaches per week and breached cases](static/description/en/14_explorer_sla.png)

14. **Trend**: the weekly median throughput of closed cases and the closed-case count.

    ![Trend tab: weekly median throughput and closed cases](static/description/en/15_explorer_tendinta.png)

15. Use the filters (dates, open / closed, attributes, *Only SLA breached*) to narrow every tab and
    every KPI.

    ![Explorer filtered on one salesperson](static/description/en/16_explorer_filtre.png)

16. In the Conformance and SLA tabs, *View cases*, a deviation or a breached case opens the list
    of the cases behind it; from a case, **Open Document** opens the sales
    order (or other case record) and each event opens its source document.

    ![Cases opened from a deviation of the Conformance tab](static/description/en/17_cazuri_din_explorer.png)
