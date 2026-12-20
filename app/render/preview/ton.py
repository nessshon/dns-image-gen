from PIL import Image

from ..common import PREVIEW_CY, background, card
from ..image.ton import CARD


def render(name: str) -> Image.Image:
    return card(background("preview/ton", name), name, cy=PREVIEW_CY, **CARD)
