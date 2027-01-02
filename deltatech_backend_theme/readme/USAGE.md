An administrator gives each company its own backend colors. The users then see at a glance in which company they work.

Before you start, make sure that you have the **Settings** administration right.

**Step 1 — Select a palette**

1. In the company menu at the top right, select the company. The setting applies only to this company.
2. Go to **Settings → General Settings**.
3. In the section **Companies**, find the setting **Backend Colors**.
4. Select a palette. A color strip shows the colors of the palette.
5. Click **Save**.

![General Settings, setting Backend Colors with the palette Midnight Blue selected, its strip of six colors and the Save button](static/description/en/01_alegere_paleta.png)

The page reloads in the new colors. All users of the company get these colors when they open or reload Odoo.

![The same settings page after the save: the menu bar, the main button and the links are dark blue](static/description/en/02_paleta_salvata.png)

**Step 2 — Generate the palette from the logo**

Use this step in place of a ready-made palette.

1. In **Backend Colors**, select **Company Logo**.
2. Click **Save**. If **Starting Color** is empty, the module reads the main color of the logo.
3. If the second color of the logo fits better, click **Use Second Logo Color**.
4. If no logo color fits, select another **Starting Color** and click **Save**.

![Backend Colors with the option Company Logo: the starting color is teal, as the logo, and the buttons Use Main Logo Color and Use Second Logo Color are below it](static/description/en/03_paleta_din_logo.png)

If **Starting Color** already has a color, the module keeps it. To read the logo again, click **Use Main Logo Color**.

The module takes only the hue and the intensity from the starting color. It sets the lightness itself, so that the texts stay readable.

**Step 3 — Switch the company**

1. Open the company menu at the top right.
2. Click the name of another company.

![The customer list in the teal colors of RO Company, with the company menu open and the companies RO Company and RO Servicii](static/description/en/04_meniu_companii.png)

The page reloads in the colors of that company.

![The same customer list after the switch to RO Servicii, now in the dark red colors of the palette Rosewood](static/description/en/05_alta_companie.png)

If several companies are active, the colors are those of the main company. The menu bar shows the name of this company.

**Home screen of Odoo Enterprise**

With a palette, the top bar of the home screen has the palette color. The module removes the standard background picture. A background picture that you selected stays.

![The home screen of Odoo Enterprise for RO Company: the top bar is teal and there is no background picture](static/description/en/07_ecran_start.png)

**Dark mode**

On Odoo Enterprise, each palette also has a dark version. Odoo uses it for the users who select the theme **Dark** in **My Preferences**. Odoo Community has no dark mode.

![The customer list of RO Company in dark mode: dark teal background, light text](static/description/en/06_mod_intunecat.png)

**New logo**

A new logo does not change the palette. To take its colors, go to **Backend Colors** and click **Use Main Logo Color**.

**SVG logo**

The module cannot read the colors of an SVG logo. Select the **Starting Color** yourself, then click **Save**.

**Return to the colors of Odoo**

In **Backend Colors**, select **Odoo Standard** and click **Save**.
