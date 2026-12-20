from PIL import Image

from ..common import DARK, WHITE, background, card

CARD = dict(
    path="fonts/inter-24pt-semibold.ttf", suffix=".gram",
    px=150, max_w=999, min_px=90, pad=200, height=360, radius=116, fill=DARK, ink=WHITE,
)  # fmt: skip


def render(name: str) -> Image.Image:
    return card(background("image/gram", name), name, cy=750, **CARD)
