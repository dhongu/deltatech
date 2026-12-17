The labels of this module (criteria, levels, filters, the *Vizibilitate website* tab) are in
Romanian, also when the user interface is in English. They are quoted below as they appear.

## Criteria and weights

Go to **Sales > Configuration > Vizibilitate produs** (the Sales app must be installed; the menu
is shown to Sales Administrators). The list shows each criterion with its **Name**, **Code**,
**Weight** (the points it is worth) and **Active** switch, with the total under **Weight**.
A Settings administrator can change the weights in the list, reorder the criteria and switch
them off. Weights cannot be negative. The score is computed against the total of the active
criteria, so it stays between 0 and 100.

![Criterii vizibilitate produs list: eight active criteria worth 25, 18, 15, 12, 10, 10, 5 and 5 points, total 100; the Weight and Active columns are highlighted](static/description/en/01_criterii_vizibilitate.png)

Changing a weight does not recompute the existing products. Select at least one criterion and
click **Actions > Recalculează scorurile de vizibilitate**: all products are recomputed,
archived ones included.

![Criteria list with all rows selected and the Actions menu open on Recalculează scorurile de vizibilitate](static/description/en/02_recalculare_scoruri.png)

## The score on the product

Open a product (**Sales > Products > Products**). On the **General Information** tab, the
**Vizibilitate** field shows the score, the level in its color and, next to it, *Publicat* or
*Nepublicat* (published or not). Publishing is not part of the score.

![Product form of Raft metalic 5 polițe: the Vizibilitate field shows 58% · Slab in orange and the Nepublicat tag](static/description/en/03_produs_indicator.png)

The **Vizibilitate website** tab shows the **Scor vizibilitate** bar and the **Nivel
vizibilitate**, then:

- **Ce reduce vizibilitatea** - one red row per missing criterion, with the points lost
  (`0 / 25`);
- **Îndeplinit** - one green tag per criterion met, with the points earned (`+18`).

Fill in what is missing on the product, starting with the criteria worth the most points.
The score changes as soon as a checked field changes, already in the form. For example, adding
the *Mobilier birou* category on the **Sales** tab (**Categories**) takes the shelf from 58%
(Slab) to 70% (Bun).

![Vizibilitate website tab of the shelf: score 58 %, level Slab, red rows for SEO 0/25, Categorie publică 0/12 and Cod produs 0/5, five green tags under Îndeplinit](static/description/en/04_produs_defalcare.png)

A product that meets every criterion has 100 % and the level *Optim*.

![Vizibilitate website tab of Lampă de birou LED: score 100 %, level Optim, all eight criteria met](static/description/en/05_produs_optim.png)

What each default criterion checks:

| Criterion | Met when | Points |
|---|---|---|
| SEO complet | the SEO title, description and keywords are all set (website editor, **Optimize SEO**) | 25 |
| Imagine principală | the product has an image | 18 |
| Descriere website | the description of the product page on the website is not empty | 15 |
| Categorie publică | the product has at least one eCommerce category | 12 |
| Galerie de imagini | the product has at least two extra images (**eCommerce Media**) | 10 |
| Descriere eCommerce | the eCommerce description is not empty | 10 |
| Preț de vânzare setat | the sales price is above zero | 5 |
| Cod produs (SKU) | the **Internal Reference** is set | 5 |

Levels: *Invizibil* 0-39 (red), *Slab* 40-69 (orange), *Bun* 70-89 (green on the form, teal in the list), *Optim* 90-100
(dark green).

On a product with several variants the *Cod produs (SKU)* criterion is never met, as the
Internal Reference is set on the variants; the *Vizibilitate website* tab also shows on the
variant form, with the score of the product.

## Finding the products to improve

In the product list, open the optional columns selector at the end of the header and tick
**Scor vizibilitate** and **Nivel vizibilitate** (hidden by default).

![Product list with the Scor vizibilitate and Nivel vizibilitate columns: Cablu prelungitor 10 % Invizibil, Lampă de birou LED 100 % Optim, Raft metalic 58 % Slab, Scaun ergonomic 75 % Bun](static/description/en/06_lista_coloane_vizibilitate.png)

In the search, use the filter **Vizibilitate: necesită atenție** (levels Invizibil and Slab)
or **Vizibilitate: invizibil**, and group by **Nivel vizibilitate**. Start with the
*Invizibil* group. The figure on the group row under *Scor vizibilitate* is the sum of the
scores, not an average.

![Product list filtered on Vizibilitate: necesită atenție and grouped by Nivel vizibilitate: the Invizibil group with the extension cable and the Slab group with the shelf](static/description/en/07_filtru_necesita_atentie.png)
