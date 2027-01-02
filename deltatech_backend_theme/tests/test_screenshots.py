# © 2027 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi pentru fișa consultant (RO), pentru readme/USAGE.md (EN) și GIF-ul demo.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_backend_theme,deltatech_doc_screenshots \
#       --test-tags=fise_screenshots --stop-after-init
import base64
import io
import os
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.gif_recorder import GifRecorder
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

SETTING = "#backend_theme_setting"
SCROLL = f"document.querySelector('{SETTING}').scrollIntoView({{block: 'center'}});"
SELECT_PALETTE = (
    """async () => {
    const field = document.querySelector("#backend_theme_setting [name='backend_palette']");
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    const select = field.querySelector("select");
    if (select) {
        select.value = [...select.options].find((o) => o.value.includes("midnight")).value;
        select.dispatchEvent(new Event("change", {bubbles: true}));
    } else {
        field.querySelector("input").click();
        await wait(500);
        [...document.querySelectorAll(".o-dropdown--menu .o-dropdown-item, .o_select_menu_item")]
            .find((e) => /Midnight|nocturn/.test(e.textContent)).click();
    }
    await wait(500);
    """
    + SCROLL
    + "}"
)


def _logo():
    """Invented logo: a large teal shape, which gives the main color, and a small orange dot."""
    image = Image.new("RGB", (400, 200), "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((30, 30, 250, 170), 30, fill="#0b7285")
    draw.ellipse((280, 60, 360, 140), fill="#d9825b")
    stream = io.BytesIO()
    image.save(stream, "PNG")
    return base64.b64encode(stream.getvalue())


def _save_gif(recorder, path, scale=1.0, **kwargs):
    """Save with one color table per backend palette: a table for the whole GIF turns some palettes grey."""
    groups, durations = [], []
    for frame in recorder.frames:
        image = Image.open(io.BytesIO(frame["png"])).convert("RGB")
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
        menu_color = image.getpixel((image.width // 4, 5))
        if not groups or groups[-1][0] != menu_color:
            groups.append((menu_color, []))
        groups[-1][1].append(image)
        durations.append(max(20, int(frame["ms"])))
    images = []
    for _menu_color, group in groups:
        sample = [group[0], group[len(group) // 2], group[-1]]
        sheet = Image.new("RGB", (group[0].width, group[0].height * len(sample)))
        for number, image in enumerate(sample):
            sheet.paste(image, (0, number * image.height))
        table = sheet.quantize(256)
        images += [image.quantize(palette=table, dither=0) for image in group]
    images[0].save(path, save_all=True, append_images=images[1:], duration=durations, loop=0)
    return len(images), sum(durations)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestBackendThemeScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_backend_theme"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.company = cls.prepare_ro_company()
        cls.company.write({"logo": _logo(), "backend_palette": "standard", "backend_palette_color": False})
        cls.other_company = cls.env["res.company"].create({"name": "RO Servicii", "backend_palette": "rosewood"})
        cls.admin = cls.env.ref("base.user_admin")
        cls.admin.write({"company_id": cls.company.id, "company_ids": [(6, 0, (cls.company | cls.other_company).ids)]})
        names = ["Atelier Nord", "Casa Verde", "Depozit Vest", "Editura Crin", "Ferma Dealu", "Grădina Mare"]
        names += ["Instal Prim", "Lemn Construct", "Mobila Sud", "Panificație Est", "Service Rapid", "Tipar Expres"]
        partners = cls.env["res.partner"].create(
            [
                {
                    "name": name,
                    "is_company": True,
                    "email": "office@example.ro",
                    "phone": f"+40 21 555 01{number:02d}",
                    "country_id": cls.env.ref("base.ro").id,
                }
                for number, name in enumerate(names)
            ]
        )
        # only the partners above, so that the pictures do not depend on the data of the database
        partner_action = cls.env["ir.actions.act_window"].create(
            {
                "name": "Customers",
                "res_model": "res.partner",
                "view_mode": "list,form",
                "domain": [("id", "in", partners.ids)],
            }
        )
        partner_action.with_context(lang="ro_RO").name = "Clienți"
        cls.settings_url = f"action={cls.env.ref('base.res_config_setting_act_window').id}"
        cls.partners_url = f"action={partner_action.id}&view_type=list"
        cls.env.flush_all()

    def _capture(self, **kwargs):
        setting = {"url": self.settings_url, "wait": SETTING, "timeout": 60000, "eval": f"() => {{{SCROLL}}}"}
        viewport = (1400, 800)
        palette = f"{SETTING} div[name='backend_palette']"

        def shoot(*shots):
            self.env.flush_all()
            self.capture_screenshots(list(shots), viewport=viewport, **kwargs)

        self.company.write({"backend_palette": "standard", "backend_palette_color": False})
        self.admin.company_id = self.company
        shoot(
            {
                **setting,
                "name": "01_alegere_paleta.png",
                "eval": SELECT_PALETTE,
                "highlight": [palette, ".o_form_button_save"],
            }
        )
        self.company.backend_palette = "midnight"
        shoot({**setting, "name": "02_paleta_salvata.png"})
        self.company.backend_palette = "logo"
        shoot(
            {
                **setting,
                "name": "03_paleta_din_logo.png",
                "highlight": [
                    f"{SETTING} div[name='backend_palette_color']",
                    "button[name='action_backend_palette_second_color']",
                ],
            },
            {
                "url": self.partners_url,
                "wait": ".o_list_view, .o_kanban_view",
                "name": "04_meniu_companii.png",
                "click_btn": ".o_switch_company_menu button",
                "wait_after": ".log_into",
                "highlight": ".o_switch_company_menu button",
            },
        )
        self.admin.company_id = self.other_company
        shoot({"url": self.partners_url, "wait": ".o_list_view, .o_kanban_view", "name": "05_alta_companie.png"})
        self.admin.company_id = self.company
        if "web_enterprise" in self.env.registry._init_modules:
            shoot({"path": "/odoo", "wait": ".o_home_menu", "name": "07_ecran_start.png"})
            settings = self.env["res.users.settings"]._find_or_create_for_user(self.admin)
            settings.color_scheme = "dark"
            shoot({"url": self.partners_url, "wait": ".o_list_view, .o_kanban_view", "name": "06_mod_intunecat.png"})
            settings.color_scheme = "light"

    def test_capture_fise(self):
        self._capture()

    def test_capture_usage(self):
        self._capture(lang="en_US")

    def _gif_steps(self):
        palette = f"{SETTING} div[name='backend_palette']"
        setting = {"goto": self.settings_url, "wait": SETTING, "timeout": 60000, "eval": f"() => {{{SCROLL}}}"}

        def choose(label):
            return [
                {"click": f"{palette} input", "wait_after": ".o_select_menu_item"},
                {"click": f".o_select_menu_item:has-text('{label}')", "hold": 1200},
            ]

        return [
            {**setting, "caption": "Every company starts with the colors of Odoo", "hold": 1500},
            {"caption": "An administrator picks a palette for this one"},
            *choose("Midnight Blue"),
            {"click": ".o_form_button_save", "hold": 200},
            {**setting, "caption": "The page reloads in Midnight Blue", "hold": 1800},
            {"caption": "The palette can also come from the company logo"},
            *choose("Company Logo"),
            {"click": ".o_form_button_save", "hold": 200},
            {**setting, "caption": "The logo is teal, so the backend turns teal", "hold": 2000},
            {
                "goto": self.partners_url,
                "wait": ".o_list_view, .o_kanban_view",
                "caption": "Another company has its own colors",
                "click": ".o_switch_company_menu button",
                "wait_after": ".log_into",
                "hold": 1000,
            },
            {"click": ".log_into:has-text('RO Servicii')", "hold": 200},
            {
                "wait": ".o_switch_company_menu:has-text('RO Servicii')",
                "caption": "One look is enough to know where you work",
                "hold": 2500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        with patch.object(GifRecorder, "save", _save_gif):
            self.capture_gif(self._gif_steps(), lang="en_US", hide_systray=False)

    def test_capture_palettes(self):
        """The four fixed palettes side by side, for the banner and the Apps page."""
        folder = self.screenshots_dir("en_US")
        size = (500, 349)
        sheet = Image.new("RGB", (size[0] * 2, size[1] * 2), "white")
        self.admin.company_id = self.company
        for number, palette in enumerate(("midnight", "rosewood", "sage", "mocha")):
            self.company.backend_palette = palette
            self.env.flush_all()
            name = f"palette_{palette}.png"
            self.capture_screenshots(
                [
                    {
                        "url": self.partners_url,
                        "wait": ".o_list_view",
                        "name": name,
                        # the search box would be cut in two by the edge of the tile
                        "eval": "() => { document.querySelector('.o_cp_searchview').style.visibility = 'hidden'; }",
                    }
                ],
                viewport=(1000, 700),
                hide_systray=True,
                lang="en_US",
            )
            path = os.path.join(folder, name)
            with Image.open(path) as tile:
                # the top left corner: the menu bar, the main button and the first lines
                tile = tile.convert("RGB").crop((0, 0, *size))
                sheet.paste(tile, ((number % 2) * size[0], (number // 2) * size[1]))
            os.remove(path)
        sheet.save(os.path.join(folder, "palettes.png"), optimize=True)
