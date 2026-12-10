Shows the list of a hierarchical model (product categories, stock locations, analytic plans,
departments, any model with a parent field) as a tree: the top level first, the branches open with
a click, and every node shows the total of its whole subtree.

- **One button, every hierarchical list** — a “Tree” button appears right after the view switcher
  buttons (list, kanban, …) of the lists of a model with a parent field; a click turns the tree on
  or off. The choice is remembered in the browser. A list view
  declared with `js_class="list_tree"` opens as a tree from the start.
- **Branches on demand** — a row with children shows an arrow and the number of its children. A
  click opens the branch, a second click closes it with all its open descendants. Only the open
  levels are loaded, so large trees stay fast.
- **Subtree totals** — in the columns summed in the list (`sum` in the arch), a node with children
  shows the total of the node and of all its descendants, also the ones not opened yet.
- **Search inside the tree** — with a search or a filter, the matching records are shown in their
  branches, opened down to them; the ancestors that do not match are shown muted.
- **Still the Odoo list** — sorting orders the records inside each branch, grouping falls back to
  the usual grouped list, and editing, selection, actions and export work as before. Every number
  is read with the user's own access rights and companies. Lists that already come with their own
  view type from another module (for example the project tasks) keep it and show no tree button.

**Odoo Online** — the module contains no Python code, only JavaScript, a style sheet and XML
templates. Besides Odoo.sh and on-premise installations, it can be used on Odoo Online (Custom
plan): download the zip and load it from **Apps > Import Module**.
