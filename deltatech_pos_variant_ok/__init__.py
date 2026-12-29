# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from . import models


def post_init_hook(env):
    env["product.product"]._init_variant_ok(["variant_pos_ok"])
