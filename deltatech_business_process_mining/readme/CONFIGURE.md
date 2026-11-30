The configuration is done by a user of the **Business Admin** group.

1. Open **Business process → Business process** and choose (or import from the **Process
   Library**) the process to analyse, e.g. *Order to Cash (process mining)*.
2. In the **Process Mining** tab set the **Case Model** (e.g. *Sales Order*), an optional
   case domain and the **End Activities** (e.g. *Invoice Paid*, *Order Cancelled*).
3. In **Reference Flow**, link each step to a **transaction**; mark steps that may be missing
   as **Optional** and give the same **Parallel Group** to steps that may happen in any order
   (e.g. *Delivered* and *Invoice Created*).
4. Open each transaction (**Business process → Configuration → Transactions**, or
   **Process Mining → Event Rules**) and add its **Event Rules**:
   - *Record created* — the creation of a source record;
   - *Tracked field changed* — a tracked field changed to one of the values in **New Value**
     (technical values, comma separated; empty = any change);
   - *Date field* — the value of a date / datetime field;
   - **Link to Case** — field path from the source record to the case record; empty when the
     source record is the case.
5. Add **Attributes** (field paths on the case record, categorical or numeric) and **SLAs**
   (from activity → to activity, limit in days).
6. Press **Test Rules**: each rule shows how many events it would produce, and warns when a
   field is not tracked.
7. Press **Extract Events**. Tick **Hourly Incremental Update** to keep the data up to date.
