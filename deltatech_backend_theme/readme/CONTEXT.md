**One compiled stylesheet per palette and mode.** The palette replaces the standard stylesheet; it is not added to it. Overriding CSS variables in the browser was tried and rejected: more than half of the declarations that change with the brand color are plain colors, computed by SCSS when the stylesheet is compiled.

**The same mapping for all palettes.** A palette is a list of six colors. `theme_light.scss` and `theme_dark.scss` turn them into the variables of Odoo. The four fixed palettes are SCSS files; the logo palette is an SCSS attachment, included through `ir.asset` records. These records add the attachment to the base bundles of the manifest, so that an update of the module also reaches the logo palettes.

**Fixed lightness.** The logo color gives only the hue and the saturation. The lightness of the six steps is fixed (OKLCH), which keeps the texts readable for any logo.

**No automatic change with the logo.** The users would find other colors without knowing why.
