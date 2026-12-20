from PIL import Image

from ..common import PREVIEW_CY, background, card
from ..image.gram import CARD


def render(name: str) -> Image.Image:
    return card(background("preview/gram", name), name, cy=PREVIEW_CY, **CARD)
