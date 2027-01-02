# © 2027 Terrabit
# See README.rst file on addons root folder for license details

import base64
import colorsys
import io
import re

from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, TransactionCase, tagged
from odoo.tools import file_open

from odoo.addons.base.models.assetsbundle import ScssStylesheetAsset

from .. import uninstall_hook
from ..color_scale import color_scale

MODULE = "deltatech_backend_theme"
PALETTES = ("midnight", "rosewood", "sage", "mocha")
# Text and background variables that must stay readable.
PAIRS = (
    ("navbar-entry-color", "navbar-background"),
    ("navbar-entry-color", "navbar-entry-bg--hover"),
    ("white", "brand-primary"),
    ("action", "view"),
    ("action", "webclient-background-color"),
    ("text", "view"),
    ("muted", "view"),
)


def make_logo(*colors):
    """Base64 PNG with one vertical band per color; the first band is the widest."""
    image = Image.new("RGB", (100, 50), colors[0])
    for index, color in enumerate(colors[1:]):
        image.paste(color, (70 + index * 15, 0, 85 + index * 15, 50))
    stream = io.BytesIO()
    image.save(stream, "PNG")
    return base64.b64encode(stream.getvalue())


def contrast(first, second):
    def luminance(color):
        channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        channels = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return sum(c * w for c, w in zip(channels, (0.2126, 0.7152, 0.0722), strict=True))

    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@tagged("post_install", "-at_install")
class TestBackendTheme(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env["res.company"].create({"name": "TEST Theme", "logo": make_logo("#1060c0", "#c02020")})

    def _bundle_css(self, color_scheme):
        bundle = self.company._get_backend_theme_bundle(color_scheme)
        asset = self.env["ir.qweb"]._get_asset_bundle(bundle, css=True, js=False)
        css = b"".join(attachment.raw for attachment in asset.css()).decode().lower()
        self.assertFalse(asset.css_errors)
        return css

    def _theme_colors(self, palette_scss, mode):
        """Colors given by the palette and the mapping, as compiled by Odoo."""
        with file_open(f"{MODULE}/static/src/scss/theme_{mode}.scss") as file:
            source = palette_scss + file.read()
        names = ["navbar-entry-color", "navbar-background", "navbar-entry-bg--hover"]
        names += ["brand-primary", "action", "webclient-background-color"]
        variables = {name: f"$o-{name}" for name in names}
        variables["view"] = "$o-gray-200" if mode == "dark" else "#ffffff"
        declarations = "".join(f"--{name}: #{{{value}}};" for name, value in variables.items())
        source += f".t {{{declarations}}}"
        css = ScssStylesheetAsset(None, inline="// test").compile(source)
        colors = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})\b", css))
        colors["white"] = "#ffffff"
        # Text colors of Odoo Enterprise, which the palettes do not change.
        colors.update(
            {"text": "#e4e4e4", "muted": "#b1b3bc"} if mode == "dark" else {"text": "#111827", "muted": "#5f636f"}
        )
        return colors

    def _check_contrast(self, palette_scss, label):
        for mode in ("light", "dark"):
            colors = self._theme_colors(palette_scss, mode)
            for text, background in PAIRS:
                with self.subTest(palette=label, mode=mode, text=text, background=background):
                    self.assertGreaterEqual(contrast(colors[text], colors[background]), 4.5)

    def test_standard_by_default(self):
        """A new company keeps the standard colors."""
        self.assertEqual(self.company.backend_palette, "standard")
        self.assertFalse(self.company._get_backend_theme_bundle("light"))

    def test_fixed_palettes_compile(self):
        """Every fixed palette gives a stylesheet with its own colors."""
        for palette in PALETTES:
            self.company.backend_palette = palette
            with file_open(f"{MODULE}/static/src/scss/palettes/{palette}.scss") as file:
                colors = re.findall(r"#[0-9a-f]{6}", file.read())
            self.assertEqual(len(colors), 6)
            self.assertIn(colors[2], self._bundle_css("light"))
            self.assertIn(colors[0], self._bundle_css("dark"))

    def test_status_colors_unchanged(self):
        """Success, info, warning and danger are the same as in the standard stylesheet."""
        pattern = r"--(success|info|warning|danger):\s*([^;}]+)"
        standard = self.env["ir.qweb"]._get_asset_bundle("web.assets_web", css=True, js=False)
        expected = re.findall(pattern, b"".join(a.raw for a in standard.css()).decode().lower())
        self.assertTrue(expected)
        self.company.backend_palette = "rosewood"
        self.assertEqual(re.findall(pattern, self._bundle_css("light")), expected)

    def test_logo_color_is_filled(self):
        """The logo palette starts from the main logo color."""
        self.company.backend_palette = "logo"
        main = self.company._get_backend_logo_colors()[0]
        self.assertEqual(self.company.backend_palette_color, main)
        self.assertIn(color_scale(main)[2], self._bundle_css("light"))
        self.assertIn(color_scale(main)[0], self._bundle_css("dark"))

    def test_logo_color_change(self):
        """Another starting color gives another stylesheet, at another address."""
        self.company.write({"backend_palette": "logo", "backend_palette_color": "#1060c0"})
        bundle = self.company._get_backend_theme_bundle("light")
        before = self.env["ir.qweb"]._get_asset_link_urls(bundle)
        self.company.backend_palette_color = "#c02020"
        self.assertNotEqual(self.env["ir.qweb"]._get_asset_link_urls(bundle), before)
        self.assertIn(color_scale("#c02020")[2], self._bundle_css("light"))

    def test_settings_logo_buttons(self):
        """The settings buttons take the main and the second logo color."""
        main, second = self.company._get_backend_logo_colors()
        self.assertNotEqual(main, second)
        settings = self.env["res.config.settings"].with_company(self.company).create({})
        settings.action_backend_palette_second_color()
        self.assertEqual(self.company.backend_palette, "logo")
        self.assertEqual(self.company.backend_palette_color, second)
        settings.action_backend_palette_main_color()
        self.assertEqual(self.company.backend_palette_color, main)

    def test_new_logo_keeps_palette(self):
        """Replacing the logo does not change the colors by itself."""
        self.company.backend_palette = "logo"
        color = self.company.backend_palette_color
        self.company.logo = make_logo("#208020")
        self.assertEqual(self.company.backend_palette_color, color)

    def test_logo_without_color(self):
        """A white logo cannot give a palette; a manual color can."""
        self.company.logo = make_logo("#ffffff")
        with self.assertRaises(ValidationError):
            self.company.backend_palette = "logo"
        self.company.write({"backend_palette": "logo", "backend_palette_color": "#1060c0"})
        self.assertTrue(self._bundle_css("light"))

    def test_company_visible_in_top_bar(self):
        """The CSS variables of the top bar follow the palette, in every stylesheet."""
        for palette in (*PALETTES, "logo"):
            self.company.backend_palette = palette
            for mode in ("light", "dark"):
                css = self._bundle_css(mode)
                last = re.findall(r"--navbar-entry-backgroundcolor--hover:\s*([^;}]+)", css)[-1].strip()
                text = re.findall(r"--navbar-brand-color:\s*(#[0-9a-f]{6})", css)[-1]
                with self.subTest(palette=palette, mode=mode):
                    self.assertGreaterEqual(contrast("#ffffff", last), 4.5)
                    self.assertGreaterEqual(contrast(text, last), 4.5)

    def test_invalid_color(self):
        """Only a plain color is accepted, never other SCSS code."""
        for value in ("blue", "#12345", "#123456;} body{display:none", "#123456\n"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                self.company.write({"backend_palette": "logo", "backend_palette_color": value})

    def test_records_removed(self):
        """Leaving the logo palette removes its attachment and asset records."""
        self.company.backend_palette = "logo"
        domain = [("bundle", "like", f"{MODULE}.company_{self.company.id}_")]
        attachment_domain = [("url", "=like", f"/_custom/{MODULE}/company_{self.company.id}_%.scss")]
        self.assertEqual(self.env["ir.asset"].search_count(domain), 4)
        self.assertEqual(self.env["ir.attachment"].search_count(attachment_domain), 1)
        self.company.backend_palette = "mocha"
        self.assertFalse(self.env["ir.asset"].search_count(domain))
        self.assertFalse(self.env["ir.attachment"].search_count(attachment_domain))

    def test_uninstall_removes_records(self):
        """Uninstalling removes the logo palettes, of archived companies too."""
        self.company.backend_palette = "logo"
        self.company.active = False
        uninstall_hook(self.env)
        domain = [("bundle", "like", f"{MODULE}.company_")]
        attachment_domain = [("url", "=like", f"/_custom/{MODULE}/%")]
        self.assertFalse(self.env["ir.asset"].search_count(domain))
        self.assertFalse(self.env["ir.attachment"].search_count(attachment_domain))

    def test_contrast_fixed_palettes(self):
        """Texts of the fixed palettes have a contrast of at least 4.5:1."""
        for palette in PALETTES:
            with file_open(f"{MODULE}/static/src/scss/palettes/{palette}.scss") as file:
                self._check_contrast(file.read(), palette)

    def test_contrast_any_logo(self):
        """Texts stay readable whatever the logo color is."""
        starts = ["#000000", "#ffffff", "#808080"]
        for hue in range(0, 360, 15):
            for saturation, value in ((0.4, 0.5), (1, 1)):
                rgb = colorsys.hsv_to_rgb(hue / 360, saturation, value)
                starts.append("#" + "".join(f"{round(255 * channel):02x}" for channel in rgb))
        for start in starts:
            scss = "".join(f"$dbt-color-{i}: {c};\n" for i, c in enumerate(color_scale(start), 1))
            self._check_contrast(scss, start)


@tagged("post_install", "-at_install")
class TestBackendThemeHttp(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Company = cls.env["res.company"]
        cls.company_a = Company.create({"name": "TEST A", "backend_palette": "midnight"})
        cls.company_b = Company.create({"name": "TEST B", "logo": make_logo("#1060c0"), "backend_palette": "logo"})
        cls.company_c = Company.create({"name": "TEST C", "backend_palette": "sage"})
        cls.company_std = Company.create({"name": "TEST Standard"})
        companies = cls.company_a | cls.company_b | cls.company_std
        cls.user = cls.env["res.users"].create(
            {
                "name": "TEST Theme User",
                "login": "test_theme_user",
                "password": "test_theme_user",
                "company_id": cls.company_a.id,
                "company_ids": [(6, 0, companies.ids)],
                "group_ids": [(6, 0, cls.env.ref("base.group_user").ids)],
            }
        )

    def _stylesheets(self, *companies, dark=False):
        self.authenticate("test_theme_user", "test_theme_user")
        self.opener.cookies.pop("cids", None)
        if companies:
            self.opener.cookies["cids"] = "-".join(str(company.id) for company in companies)
        if dark:
            self.opener.cookies["color_scheme"] = "dark"
        page = self.url_open("/odoo").text
        tags = re.findall(r'<link[^>]+media="screen"[^>]*>', page)
        links = [re.search(r'href="([^"]+)"', tag).group(1) for tag in tags if "stylesheet" in tag]
        for link in links:
            self.assertEqual(self.url_open(link).status_code, 200)
        return [link.split("/")[-1].removesuffix(".css").removesuffix(".min") for link in links]

    def test_main_active_company_decides(self):
        """The first active company gives the colors, even with several companies active."""
        self.assertEqual(self._stylesheets(self.company_a, self.company_b), [f"{MODULE}.midnight_light"])
        logo_bundle = f"{MODULE}.company_{self.company_b.id}_light"
        self.assertEqual(self._stylesheets(self.company_b, self.company_a), [logo_bundle])

    def test_standard_company(self):
        """A company without a palette loads only the standard stylesheet."""
        self.assertEqual(self._stylesheets(self.company_std), ["web.assets_web"])

    def test_default_and_forbidden_company(self):
        """Without an allowed company in the cookie, the default company of the user decides."""
        self.assertEqual(self._stylesheets(), [f"{MODULE}.midnight_light"])
        self.assertEqual(self._stylesheets(self.company_c), [f"{MODULE}.midnight_light"])

    def test_dark_mode(self):
        """In dark mode the dark version of the palette is loaded (Enterprise only)."""
        if "web_enterprise" not in self.env.registry._init_modules:
            self.skipTest("Odoo Community has no dark mode")
        self.assertEqual(self._stylesheets(self.company_a, dark=True), [f"{MODULE}.midnight_dark"])
