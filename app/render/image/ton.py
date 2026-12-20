from PIL import Image

from ..common import WHITE_CARD, background, card

CARD = dict(path="fonts/jetbrains-mono-extrabold.ttf", suffix=".ton", **WHITE_CARD)


def render(name: str) -> Image.Image:
    return card(background("image/ton", name), name, cy=750, **CARD)
