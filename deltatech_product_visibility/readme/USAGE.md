## Criteria and weights

Go to **Website > eCommerce > Products > Product Visibility**. The menu is shown
to Sales Administrators and Settings administrators; the Sales app is not needed. The list shows each criterion with its **Name**, **Code**,
**Weight** (the points it is worth) and **Active** switch, with the total under **Weight**.
A Settings administrator can change the weights in the list, reorder the criteria and switch
them off. Weights cannot be negative. The score is computed against the total of the active
criteria, so it stays between 0 and 100.

![Product Visibility Criteria list: eight active criteria worth 25, 18, 15, 12, 10, 10, 5 and 5 points, total 100; the Weight and Active columns are highlighted](static/description/en/01_criterii_vizibilitate.png)

Changing a weight does not recompute the existing products. Select at least one criterion and
click **Actions > Recompute Visibility Scores**: all products are recomputed, archived ones
included. Only Settings administrators see and run this action.

![Criteria list with all rows selected and the Actions menu open on Recompute Visibility Scores](static/description/en/02_recalculare_scoruri.png)

## The score on the product

Open a product (**Sales > Products > Products**). On the **General Information** tab, the
**Visibility** field shows the score, the level in its color and, next to it, *Published* or
*Unpublished*. Publishing is not part of the score.

![Product form of Raft metalic 5 polițe: the Visibility field shows 58% · Weak in orange and the Unpublished tag](static/description/en/03_produs_indicator.png)

The **Website Visibility** tab shows the **Visibility Score** bar and the **Visibility
Level**, then:

- **What lowers the visibility** - one red row per missing criterion, with the points lost
  (`0 / 25`);
- **Met** - one green tag per criterion met, with the points earned (`+18`).

Fill in what is missing on the product, starting with the criteria worth the most points.
The score changes as soon as a checked field changes, already in the form. For example, adding
the *Mobilier birou* category on the **Sales** tab (**Categories**) takes the shelf from 58%
(Weak) to 70% (Good).

![Website Visibility tab of the shelf: score 58 %, level Weak, red rows for SEO 0/25, Public category 0/12 and Internal reference 0/5, five green tags under Met](static/description/en/04_produs_defalcare.png)

A product that meets every criterion has 100 % and the level *Optimal*.

![Website Visibility tab of Lampă de birou LED: score 100 %, level Optimal, all eight criteria met](static/description/en/05_produs_optim.png)

What each default criterion checks:

| Criterion | Met when | Points |
|---|---|---|
| Complete SEO | the SEO title, description and keywords are all set (website editor, **Optimize SEO**) | 25 |
| Main image | the product has an image | 18 |
| Website description | the description of the product page on the website is not empty | 15 |
| Public category | the product has at least one eCommerce category | 12 |
| Image gallery | the product has at least two extra images (**eCommerce Media**) | 10 |
| eCommerce description | the eCommerce description is not empty | 10 |
| Sales price set | the sales price is above zero | 5 |
| Internal reference (SKU) | the **Internal Reference** is set on the product or, for a product with variants, on at least one active variant | 5 |

Levels: *Invisible* 0-39 (red), *Weak* 40-69 (orange), *Good* 70-89 (teal), *Optimal* 90-100
(green), with the same colors on the form and in the list.

The *Website Visibility* tab also shows on the variant form, with the score of the product.

## Finding the products to improve

In the product list, open the optional columns selector at the end of the header and tick
**Visibility Score** and **Visibility Level** (hidden by default).

![Product list with the Visibility Score and Visibility Level columns: Cablu prelungitor 10 % Invisible, Lampă de birou LED 100 % Optimal, Raft metalic 58 % Weak, Scaun ergonomic 75 % Good](static/description/en/06_lista_coloane_vizibilitate.png)

In the search, use the filter **Visibility: needs attention** (levels Invisible and Weak)
or **Visibility: invisible**, and group by **Visibility Level**. Start with the
*Invisible* group. The figure on the group row under *Visibility Score* is the sum of the
scores, not an average.

![Product list filtered on Visibility: needs attention and grouped by Visibility Level: the Invisible group with the extension cable and the Weak group with the shelf](static/description/en/07_filtru_necesita_atentie.png)
