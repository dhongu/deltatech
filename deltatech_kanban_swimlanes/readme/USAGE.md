1. Open any grouped kanban, for example **CRM > Sales > My Pipeline** (remove the **My Pipeline**
   filter to see the whole team). The usual board shows one column per stage, and a **Swimlanes**
   button appears at the right of the search bar.

   ![The standard CRM pipeline with the Swimlanes button highlighted at the right of the search bar](static/description/en/01_kanban_standard.png)

2. Click **Swimlanes**. The **Swimlanes by** list shows the fields the view offers in "Group By"
   (many2one and selection), except the column field. Pick **Salesperson**.

   ![The Swimlanes by list: Salesperson highlighted, Sales Team, Country, Lost Reason, Campaign, Medium, Source and No swimlanes](static/description/en/02_alegere_camp.png)

3. The board now has one lane per salesperson, with the stage columns inside each lane. The lane
   header shows the avatar, the number of opportunities and the total expected revenue; the search
   bar shows **Salesperson > Stage**. Drag cards between the columns of a lane as usual: only the
   stage changes.

   ![The swimlane board: the Ana Popescu lane with 10 opportunities and 153.0k, its New, Qualified, Proposition and Won columns, and the Ioana Marin lane below](static/description/en/03_benzi_agent.png)

4. Click a lane header to fold it; click again to unfold it.

   ![The Ioana Marin lane folded, with its count, total and the Click to unfold hint](static/description/en/04_banda_pliata.png)

5. Click **+** on a column of a lane to quick-create a card: it gets both the stage of the column
   and the salesperson of the lane. In swimlane mode the **New** button opens the full form.

   ![The quick create form open in the New column of the Ana Popescu lane](static/description/en/05_creare_rapida.png)

6. Grouping by two fields from the standard **Group By** menu (first the lane field, then the
   column field) gives the same board, and it can be saved as a favourite. **No swimlanes**, or
   removing the grouping facet, brings back the standard kanban.

   ![The search panel open over the swimlane board, with Salesperson and Stage checked under Group By](static/description/en/06_group_by_standard.png)
