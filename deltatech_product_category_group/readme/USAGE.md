**Step 1 — Create the team as a user group.** Activate the developer mode and go to
**Settings → Users & Companies → Groups**. Create the group and add the team members on the
**Users** tab. Only the direct members of the group count, not the users who get it through an
implied group.

![Group Paint team, Users tab highlighted, with the members Ana Pop and Mihai Ionescu](static/description/en/01_grup_echipa.png)

**Step 2 — Link the product category to the team.** Go to **Inventory → Configuration → Products →
Categories**, open the category and fill in **User Group**. The group is also found on up to three
levels of parent categories, so a group on a parent category applies to its subcategories.

![Category Paints with the User Group field set to Paint team and highlighted](static/description/en/02_categorie_grup_utilizatori.png)

**Step 3 — Select the transfers.** Go to **Inventory → Operations → Transfers → Deliveries**, or to
any list of transfers, and select the transfers. The **Responsible** button appears in the top bar.
Only **Inventory / Administrator** users see it.

![Deliveries list with four Ready deliveries selected and the Responsible button highlighted](static/description/en/03_transferuri_selectate.png)

**Step 4 — Click Responsible.** Odoo fills in the **Responsible** of each selected transfer that is
**Ready** and has no responsible. The other transfers stay as they are. For each transfer, Odoo
takes the members of the groups of its product categories that are active internal users with the
**Inventory / User** right and allowed in the company of the transfer. It chooses a member without a
**Ready** transfer in that company. If there is none, it chooses the member with the fewest **Ready**
transfers. The **Responsible** column is optional: show it from the optional columns menu.

![Deliveries list after Responsible: the Responsible column shows a member of the right team on each delivery](static/description/en/04_responsabili_atribuiti.png)

The assignment is not automatic: it runs only from the **Responsible** button, or from custom code
that calls it. A transfer stays without a responsible when no member of the groups is eligible.
