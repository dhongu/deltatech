# © 2026 Terrabit
# See README.rst file on addons root folder for license details
"""Fotografiile din capturile fișei: produse reale, compuse cu defectul pe care îl arată fiecare pas.

Produsele vin din ``deltatech_doc_screenshots`` (``product_image``). Aici se adaugă doar ce cere
scenariul: pâlnia de lângă flacon, petele, fundalul neuniform, poza lată cu siglă. Fiecare compoziție
își ține minte masca produsului principal, ca modelul AI simulat să știe ce păstrează.
"""

import base64
import io

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

from odoo.tools.misc import file_open

from odoo.addons.deltatech_doc_screenshots.tests.product_photos import product_image
from odoo.addons.deltatech_image_optimize.models.bg_mask import border_color, uniform_alpha

SIZE = 1200
WHITE = (255, 255, 255)
SHELF = "website/static/src/img/snippets_demo/s_images_mosaic_default_image_3.jpg"

#: partea de sus ocupată de un capac alb: se închide la culoare, altfel s-ar confunda cu fundalul alb
WHITE_CAPS = {"diesel_additive": 0.098, "oil_treatment": 0.098}

#: (miniatura compoziției, masca produsului principal), pentru modelul AI simulat
_COMPOSED = []


def _cutout(key, height):
    """Produsul decupat de pe fundalul alb al fotografiei, la înălțimea cerută."""
    photo = product_image(key, SIZE)
    color = border_color(photo, 24)
    # prag mare: fără umbra din fotografie; prag mic, doar sus: păstrează și capacul alb
    alpha = uniform_alpha(photo, color, 45, 2)
    top = uniform_alpha(photo, color, 12, 2).crop((0, 0, SIZE, SIZE // 5))
    alpha.paste(top, (0, 0))
    photo.putalpha(alpha)
    photo = photo.crop(alpha.getbbox())
    if key in WHITE_CAPS:
        cap = photo.crop((0, 0, photo.width, round(photo.height * WHITE_CAPS[key])))
        red, green, blue, opacity = cap.split()
        dark = [channel.point(lambda v: round(v**2 / 255 * 0.24)) for channel in (red, green, blue)]
        photo.paste(Image.merge("RGBA", (*dark, opacity)), (0, 0))
    return photo.resize((round(photo.width * height / photo.height), height), Image.LANCZOS)


def _funnel(height):
    """Pâlnie neagră din plastic: umbrirea pe orizontală îi dă volum."""
    width = round(height * 0.62)
    # reflexia unui cilindru negru lucios, de la stânga la dreapta
    stops = [(0.0, 14), (0.16, 34), (0.26, 104), (0.34, 44), (0.6, 20), (0.86, 34), (1.0, 12)]

    def shade(pos):
        for (left, low), (right, high) in zip(stops, stops[1:], strict=False):
            if pos <= right:
                return round(low + (high - low) * (pos - left) / (right - left))
        return stops[-1][1]

    funnel = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pixels = funnel.load()
    rim, cone, middle = round(height * 0.09), round(height * 0.46), (width - 1) / 2
    for y in range(rim, height):
        if y < rim * 1.7:
            half = middle
        elif y < cone:
            half = middle - (middle * 0.82) * (y - rim * 1.7) / (cone - rim * 1.7)
        else:
            half = middle * (0.18 - 0.07 * (y - cone) / (height - cone))
        for x in range(round(middle - half), round(middle + half) + 1):
            value = shade((x - middle + half) / (2 * half))
            pixels[x, y] = (value, value, value + 2, 255)
    draw = ImageDraw.Draw(funnel)
    draw.ellipse((0, 0, width - 1, rim * 2), fill=(58, 58, 61, 255))
    draw.ellipse((width * 0.04, rim * 0.22, width * 0.96, rim * 1.82), fill=(16, 16, 18, 255))
    return funnel.filter(ImageFilter.GaussianBlur(0.8))


def _to_base64(image):
    stream = io.BytesIO()
    image.save(stream, format="JPEG", quality=90)
    return base64.b64encode(stream.getvalue())


def _compose(background, items, main=1, shadow_opacity=20):
    """Pune ``items`` (imagine, centru x, bază y) pe fundal; primele ``main`` sunt produsul."""
    image, mask = background.copy(), Image.new("L", background.size, 0)
    for index, (item, center, bottom) in enumerate(items):
        corner = (center - item.width // 2, bottom - item.height)
        # umbra de contact, sub obiect
        shadow = Image.new("L", image.size, 0)
        ImageDraw.Draw(shadow).ellipse(
            (corner[0] - 6, bottom - 14, corner[0] + item.width + 6, bottom + 10), fill=shadow_opacity
        )
        image.paste((40, 34, 30), (0, 0), shadow.filter(ImageFilter.GaussianBlur(9)))
        image.paste(item, corner, item)
        if index < main:
            mask.paste(item.getchannel("A"), corner, item.getchannel("A"))
    return image, mask


def _register(image, mask):
    _COMPOSED.append((image.resize((48, 48)), mask))
    return _to_base64(image)


def with_funnel(key):
    """Produsul pe alb, cu pâlnia alături și o pată mică pe fundal."""
    image, mask = _compose(
        Image.new("RGB", (SIZE, SIZE), WHITE), [(_cutout(key, 1040), 760, 1120), (_funnel(620), 330, 1110)]
    )
    ImageDraw.Draw(image).ellipse((110, 420, 118, 427), fill=(70, 70, 70))
    return _register(image, mask)


def on_white(key, height=1040):
    return _register(*_compose(Image.new("RGB", (SIZE, SIZE), WHITE), [(_cutout(key, height), 600, 1120)]))


def on_shelf(key):
    """Poză făcută în magazin: produsul pe un raft de lemn, în fața peretelui."""
    with file_open(SHELF, "rb") as photo:
        room = Image.open(io.BytesIO(photo.read())).convert("RGB")
    side = room.width
    box = [round(side * share) for share in (0.31, 0.31, 0.6, 0.6)]
    shelf = room.crop(box).resize((SIZE, SIZE), Image.LANCZOS).filter(ImageFilter.GaussianBlur(3))
    return _register(*_compose(shelf, [(_cutout(key, 820), 690, 850)], shadow_opacity=150))


def product_range(keys):
    """Mai multe produse din aceeași gamă, într-o singură poză."""
    items = [(_cutout(key, 760), round(SIZE * (index + 0.5) / len(keys)), 980) for index, key in enumerate(keys)]
    return _register(*_compose(Image.new("RGB", (SIZE, SIZE), WHITE), items, main=len(items)))


def wide_with_logo(key):
    """Poză lată pe gri deschis, cu produsul spre stânga și o siglă mică în colț."""
    image, mask = _compose(Image.new("RGB", (2000, SIZE), (236, 236, 236)), [(_cutout(key, 1000), 720, 1110)])
    # sub `bg_frame_min_island` procente din produs: nu lărgește pătratul
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1820, 1090, 1940, 1140), 14, fill=(150, 25, 25))
    draw.ellipse((1834, 1100, 1864, 1130), fill=WHITE)
    return _register(image, mask)


def fake_cutout(img, model_name):
    """Modelul AI simulat: păstrează doar produsul principal, ca un model real care pierde accesoriile."""
    thumb = img.convert("RGB").resize((48, 48))
    mask = min(_COMPOSED, key=lambda composed: sum(ImageStat.Stat(ImageChops.difference(thumb, composed[0])).mean))[1]
    out = img.convert("RGBA")
    out.putalpha(mask.resize(img.size))
    return out
