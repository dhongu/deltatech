1. Go to **CRM > Reporting > Pipeline Flow**. The screen opens with the **Created on** filter set
   to the current year. Four cards show the **Opportunities**, **Won**, **Lost** and **Still open**
   totals; below them, the diagram goes from **Created**, through every stage in kanban order, to
   the won stage (top) and **Lost** (bottom). Dashed arcs with ↺ are opportunities moved back to an
   earlier stage.

   ![Pipeline Flow screen: the four headline cards and the Sankey diagram from Created through New, Qualified and Proposition to Won and Lost](static/description/en/01_flux_pipeline.png)

2. Hover a flow to read it: the other flows fade out and a tooltip shows the number of
   opportunities, their expected revenue and their share of the source stage.

   ![The New to Lost flow highlighted, with its tooltip: 15 opportunities, 107,000.00 lei, 17% of New](static/description/en/02_detaliu_flux.png)

3. Click **Value** to size the flows by expected revenue instead of by number of opportunities;
   **Count** switches back. The cards and the stage labels follow the selected measure.

   ![The diagram in Value mode: the cards and the stage labels show amounts and their share of the total value](static/description/en/03_mod_valoare.png)

4. Filter from the standard CRM reporting search bar: salesperson, sales team, creation or closing
   period, won/lost filters, saved favourites. The diagram redraws for the matching opportunities.

   ![The diagram filtered on one salesperson, Ana Popescu](static/description/en/04_filtru_agent.png)

5. Click a flow or a stage to open the list of the opportunities behind it, lost ones included.

   ![The list of the opportunities of the New to Lost flow, opened from the diagram](static/description/en/05_lista_oportunitati.png)

6. When no opportunity matches the filters, the standard empty-state message is shown instead of
   the diagram.

   ![The empty screen for a salesperson without opportunities](static/description/en/06_fara_rezultate.png)
