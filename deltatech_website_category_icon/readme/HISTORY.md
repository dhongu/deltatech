## 20.0.1.4.0 (2026-12-06)

- Forward-port from 19.0.1.4.0 of the changes 19.0.1.1.0 to 19.0.1.4.0 below:
  the website options **Category Icons in List** and **Category Icon Order**,
  the shared helper `tb_category_visual` (used by the filmstrip, the left
  category list, the block Category Icon Grid and, when installed, the
  automatic category menu of Website Shop Blocks) and the block **Category Icon
  Grid**.
- Odoo 20 adaptations: the block option is declared in `website.BuilderOptions`
  and registered in `website-options`; the grid links use the category's
  `website_url`; the current website comes from `env.website`; changing either
  icon option now clears the ORM cache explicitly (Odoo 20's `website.write` no
  longer does it), so the automatic category menu follows; the sample icons of
  the empty block use Odoo icons instead of Font Awesome; the block moves to the
  eCommerce group of the editor (Odoo 20 has no Catalog group).
- Category Icon Grid route: category ids that are not integers and a limit that
  is not a number are ignored instead of raising an error.

## 19.0.1.4.0 (2026-10-22)

- New website option **Category Icon Order** (Website > Configuration >
  Settings): what the shop shows for a category, the first one found. SVG,
  image, none (default); Image, SVG, none; SVG, image, first product image;
  Image, SVG, first product image. *SVG* is the category's icon, else its
  closest parent's; *first product image* is the picture of the first published
  product of the category or its subcategories, in the shop order.
- One helper, `tb_category_visual`, decides for every place: the filmstrip, the
  left category list (which now also shows the image when the order finds one,
  in an icon-sized box; Category Icons in List still decides which categories
  show something) and the block Category Icon Grid. Website Shop Blocks uses it
  too when this module is installed.
- Filmstrip: the image is loaded by URL instead of being inlined in the page.
  A subcategory with its own image but no icon, under a parent with an icon,
  now shows the parent's icon with the default order (the parent's icon is part
  of the SVG step); choose *Image, SVG, none* to show its image first.

## 19.0.1.3.0 (2026-10-19)

- New website block **Category Icon Grid** (Catalog group of the editor): a grid
  of eCommerce categories with their icon and name, each linking to its shop
  page. Options: main categories or categories chosen by hand (kept in the
  chosen order), maximum number (1 to 48) and icon size. The page keeps only
  the options; the categories are rendered by the server on each visit, for
  the current website, so the block follows the icons of the database.
  Categories without an icon show only their name. 6 columns on desktop, 3 on
  tablets and 2 on phones.

## 19.0.1.2.0 (2026-10-17)

- The Boolean **Inherit Category Icons** becomes the choice **Category Icons in
  List**: main categories only (new default, as on agrotrac.ro: an opened
  branch stays plain text and the page light), all categories, or all
  categories with the parent's icon as fallback. A website that had the
  Boolean set gets the last choice (migration).
- Categories on top of the shop (filmstrip) without their own icon or image now
  show their closest parent's icon instead of the empty placeholder.

## 19.0.1.1.0 (2026-10-17)

- New website option **Inherit Category Icons**: in the category list, a
  subcategory without its own icon shows the icon of its closest parent that
  has one (new computed field `icon_inherited_html`).
- `currentColor` icons are documented and tested: they take the color of the
  category link.

## 20.0.1.0.1 (2026-10-17)

- The icon and the name in the category list now sit in an inner flex span,
  instead of making the link itself a flex box. Themes that restyle the link
  (Agroamat forces `display: block !important` on it) no longer push a long
  name's second line under the icon.

## 20.0.1.0.0 (2026-10-17)

- Ported to Odoo 20.0.

## 19.0.1.0.0 (2026-10-17)

- First release: SVG icon on eCommerce categories, checked against an
  allow-list when saved, shown in the left category list and in the categories
  filmstrip.
