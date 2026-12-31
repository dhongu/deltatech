# © 2026 Terrabit
# See README.rst file on addons root folder for license details
"""Teste pentru pozele de produs folosite la capturi, fără browser."""

import base64
import io

from PIL import Image

from odoo.tests import BaseCase, tagged

from .product_photos import product_image, product_photo, product_photo_keys


@tagged("post_install", "-at_install")
class TestProductPhotos(BaseCase):
    def test_every_photo_is_usable(self):
        # prinde și un fișier mutat sau șters de o versiune nouă de Odoo
        for key in product_photo_keys():
            with self.subTest(key=key):
                image = product_image(key, size=400)
                self.assertEqual((image.mode, image.size), ("RGB", (400, 400)))
                self.assertGreater(len(image.getcolors(maxcolors=400 * 400)), 100)

    def test_product_photo_is_base64_jpeg(self):
        image = Image.open(io.BytesIO(base64.b64decode(product_photo("lamp"))))
        self.assertEqual((image.format, image.size), ("JPEG", (1000, 1000)))

    def test_unknown_key_lists_available(self):
        with self.assertRaisesRegex(ValueError, "Available: .*lamp"):
            product_image("missing")
