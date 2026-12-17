## Tracking the Activity

The module adds nothing to the transfer form: operators work on receipts, deliveries and internal
transfers as usual. Every confirmation, availability check, change of a field or of a line, message
in the chatter, validation or cancellation is added, with its time, to the activity record of that
user for the transfer and the day.

![Delivery to Ferma Verde SRL in the Done state (status bar highlighted), with the demand of the fertilizer line changed to 45; the chatter shows the note written by the operator and the automatic note about the updated demand](static/description/en/01_livrare_activitate.png)

Actions done by OdooBot (automations, system imports) and the creation of a transfer are not logged.

## Reviewing the Activity Records

1. Go to **Inventory > Reporting > Activity Records** (visible to inventory administrators). The
   list opens with the **This Month** filter and has one row per transfer, user and day, with the
   **Picking**, **Change Date**, **State** and **User** columns.

![Activity Records list without filter: six rows for two users over three days, with the Change Date and User columns highlighted](static/description/en/02_lista_inregistrari.png)

2. Open a row. **Tracked Events** shows whether the user wrote a **Chatter Message**, validated the
   transfer (**Has Validated**), filled in the tracking reference (**AWB Generated**, available when
   the Delivery module is installed) and the quantity validated as **Entry**, **Exit** or
   **Internal Product Number**. The **Log** tab lists every action with its time: `Button Clicked`,
   `Updated` (old value `->` new value), `Message` and `System note`.
   The field labels and the automatic notes are written in the language of the user who did the
   action (Romanian in the screenshots below).

![Activity record of a delivery: Has Validated and Exit Product Number 48 highlighted; the Log tab lists the confirmation, the demand changed to 45, the tracking reference, the operator's message and the validation](static/description/en/03_inregistrare_jurnal.png)

3. Switch to the **Pivot** view to compare users day by day: **Validated Count** and **Chatter
   Message Count** by default; add the product quantities from **Measures**, then download the
   table to Excel if needed.

![Pivot of the activity records: users on rows, days on columns, with Validated Count and Chatter Message Count](static/description/en/04_pivot_operatori.png)

4. The **Graph** view shows the number of records by state of the transfer.

![Bar graph of the activity records by state: one Ready, five Done](static/description/en/05_grafic_stari.png)

## Automatic Cleanup

The module installs a **Data Cleaning** rule that deletes the activity records older than 2 months,
every day. Administrators can change the period (**Delta**) or switch to manual approval in
**Data Cleaning > Configuration > Rules > Recycle Records**, rule **Stock Picking Activity Record**.

![Data Cleaning rule Stock Picking Activity Record: Recycle Mode Automatic, Recycle Action Delete and Delta 2 months highlighted](static/description/en/06_regula_curatare.png)
