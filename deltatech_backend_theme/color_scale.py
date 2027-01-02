# © 2027 Terrabit
# See README.rst file on addons root folder for license details

import math

# Lightness and maximum chroma (OKLCH) of the six steps, from dark to light. The lightness is
# the same for every starting color: this is what keeps the contrast of the texts.
STEPS = ((0.20, 0.03), (0.29, 0.075), (0.40, 0.14), (0.53, 0.17), (0.76, 0.10), (0.92, 0.02))
# Below this chroma the color is a grey and its hue means nothing.
GREY_CHROMA = 0.02


def _to_linear(value):
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _from_linear(value):
    value = min(1, max(0, value))
    return 12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055


def _chroma_hue(color):
    """Chroma and hue (OKLCH) of a "#rrggbb" color."""
    r, g, b = (_to_linear(int(color[i : i + 2], 16) / 255) for i in (1, 3, 5))
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return math.hypot(a, b), math.atan2(b, a)


def _to_hex(lightness, chroma, hue):
    """Color "#rrggbb"; the chroma is lowered until the color can be shown on a screen."""
    while True:
        a, b = chroma * math.cos(hue), chroma * math.sin(hue)
        l_ = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m_ = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s_ = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
        rgb = (
            4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
            -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
            -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
        )
        if chroma < 0.001 or all(-0.0005 <= value <= 1.0005 for value in rgb):
            return "#" + "".join(f"{round(255 * _from_linear(value)):02x}" for value in rgb)
        chroma *= 0.95


def color_scale(color):
    """Six colors, from dark to light, with the hue of the given "#rrggbb" color."""
    chroma, hue = _chroma_hue(color)
    if chroma < GREY_CHROMA:
        chroma = 0
    return [_to_hex(lightness, min(chroma, max_chroma), hue) for lightness, max_chroma in STEPS]
