from PIL import Image

from ..common import WHITE_CARD, background, card

CARD = dict(path="fonts/sf-pro-rounded-bold.ttf", prefix="@", **WHITE_CARD)


def render(name: str) -> Image.Image:
    return card(background("image/gg", name), name, cy=1053, **CARD)
