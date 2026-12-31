# © 2026 Terrabit
# See README.rst file on addons root folder for license details
"""Fotografii de produs pentru datele demo din capturi.

Sursa principală sunt pozele livrate cu Odoo Community (``product``, ``point_of_sale``): se citesc
de pe disc, deci modulele nu trebuie instalate și nu se copiază nimic în suite. Ce nu are Odoo se
pune ca ``static/product_photos/<cheie>.jpg`` în acest modul și se găsește automat după numele
fișierului.
"""

import io
from pathlib import Path

from PIL import Image

from odoo.tools.binary import BinaryBytes
from odoo.tools.misc import file_open

#: cheie -> fișierul din addons-urile Odoo Community
ODOO_PHOTOS = {
    "armchair_teal": "product/static/img/product_product_d01-image.jpg",
    "armchair_beige": "product/static/img/product_product_d01b-image.jpg",
    "armchair_orange": "product/static/img/product_product_d01c-image.jpg",
    "cabinet": "product/static/img/product_product_10-image.jpg",
    "chair_teal": "product/static/img/product_product_11-image.jpg",
    "chair_yellow": "product/static/img/product_chair.jpg",
    "desk_black": "product/static/img/table04.jpg",
    "desk_glass": "product/static/img/product_product_8_glass-image.jpg",
    "desk_metal": "product/static/img/product_product_8_metal-image.jpg",
    "desk_organizer": "product/static/img/desk_organizer.jpg",
    "desk_pad": "product/static/img/desk_pad.jpg",
    "desk_white": "product/static/img/table02.jpg",
    "desk_wood": "product/static/img/product_product_8-image.jpg",
    "drawer_unit": "product/static/img/product_product_27-image.jpg",
    "flipchart": "product/static/img/product_product_20-image.png",
    "lamp": "product/static/img/product_lamp.png",
    "lamp_green": "point_of_sale/static/img/led_lamp.png",
    "markers": "point_of_sale/static/img/whiteboard_pen.png",
    "monitor_stand": "product/static/img/monitor_stand.jpg",
    "office_chair": "product/static/img/product_product_12-image.jpg",
    "pedal_bin": "product/static/img/product_product_9-image.jpg",
    "shelf": "point_of_sale/static/img/small_shelf.png",
    "shelf_unit": "point_of_sale/static/img/wall_shelf_unit.png",
    "storage_bin": "product/static/img/product_product_7-image.png",
    "storage_box": "point_of_sale/static/img/storage.png",
    "whiteboard": "point_of_sale/static/img/magnetic_board.png",
}

OWN_PHOTOS_DIR = Path(__file__).resolve().parent.parent / "static" / "product_photos"


def product_photo_keys():
    """Cheile disponibile, sortate."""
    return sorted(ODOO_PHOTOS.keys() | {path.stem for path in OWN_PHOTOS_DIR.glob("*.jpg")})


def product_image(key, size=1000):
    """Întoarce poza produsului ca imagine PIL pătrată, RGB, pe fundal alb.

    Pe ea testul poate adăuga defectul de care are nevoie (watermark, pete, descentrare).
    """
    own = OWN_PHOTOS_DIR / f"{key}.jpg"
    if own.is_file():
        data = own.read_bytes()
    elif key in ODOO_PHOTOS:
        with file_open(ODOO_PHOTOS[key], "rb") as photo:
            data = photo.read()
    else:
        raise ValueError(f"Unknown product photo {key!r}. Available: {', '.join(product_photo_keys())}")
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    scale = size / max(image.size)
    image = image.resize([max(1, round(side * scale)) for side in image.size], Image.LANCZOS)
    canvas = Image.new("RGB", (size, size), "white")
    canvas.paste(image, ((size - image.width) // 2, (size - image.height) // 2), image)
    return canvas


def encode_image(image, fmt="JPEG"):
    """Codifică o imagine PIL într-un ``BinaryValue``, gata de scris într-un câmp ``Image``."""
    stream = io.BytesIO()
    options = {"quality": 90} if fmt == "JPEG" else {}
    image.save(stream, format=fmt, **options)
    return BinaryBytes(stream.getvalue())


def product_photo(key, size=1000):
    """Poza produsului ca ``BinaryValue``: ``{"name": "Lampă de birou", "image_1920": product_photo("lamp")}``."""
    return encode_image(product_image(key, size))
