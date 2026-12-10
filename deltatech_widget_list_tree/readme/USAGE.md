For the user:

1. Open the list of a hierarchical model, for example **Inventory > Configuration > Product
   Categories**. The list is flat, and the **Tree** button shows right after the view switcher
   buttons (list, kanban, …) of the control panel.

   ![Flat list of product categories with full names such as Materials / Hardware / Hinges; the Tree button of the control panel is highlighted](static/description/en/01_comutator_arbore_lista.png)

2. Click **Tree**. The list shows the top-level records; a record with children has an arrow and
   the number of its children. The pager counts the top-level records only.

   ![Top level of the category tree: Materials with 3 children and Finished goods with 2 children have an arrow; the pressed Tree button is highlighted](static/description/en/02_arbore_nivel_sus.png)

3. Click the arrow to open a branch, and again to close it with all its open descendants.

   ![Materials and Hardware open: Aluminium profiles, Hardware with Handles and Hinges indented on the third level, then PVC profiles](static/description/en/03_ramura_deschisa.png)

4. In a column with a total, a node with children shows, in bold, the total of its whole subtree.
   The list footer keeps the usual total of the loaded rows.

   ![Task list as a tree, with Romanian sample task names: the Producție node shows 20h in bold, the total of its own 4h and of its sub-tasks; the view switcher with the Tree button, the Producție cell and the footer are highlighted](static/description/en/06_totaluri_subarbore.png)

5. Type in the search or pick a filter: the matching records appear in their branches, and the
   ancestors that do not match are shown in grey italics.

   ![Search for profiles: Materials greyed and in italics, open, with Aluminium profiles and PVC profiles under it](static/description/en/09_cautare_in_arbore.png)

6. Click **Tree** again to go back to the usual flat list. Grouping the list by a field also shows
   the usual grouped list.

For a module developer:

- To open a list directly as a tree, give the view `js_class="list_tree"`. A list that already has
  its own `js_class` from another module (for example the project tasks) shows no Tree button;
  give such a model a separate list view with `js_class="list_tree"`.
- To show subtree totals, add `sum="..."` on a stored numeric field of the list, as for the usual
  list totals.
- The parent field is found by itself: `parent_id`, or, on a model with a `parent_path` (like the
  stock locations, with `location_id`), its only many2one to the same model. Otherwise, name it in
  the action context: `{'list_tree_parent_field': 'my_parent_field'}`.
