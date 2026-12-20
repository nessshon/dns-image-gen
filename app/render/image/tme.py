import hashlib

from PIL import Image, ImageDraw

from ..common import GREY, SIZE, WHITE, background, fit, font, font_size_for_xheight, pill, u

COLORS = (
    "#66A14D", "#288576", "#5863D1", "#377E8A", "#998655", "#8D66E3", "#111518", "#6F7D8A", "#984D4B", "#D47650",
    "#E06054", "#BD66DA", "#3BA76E", "#14ACB9", "#43A34E", "#C49A3F", "#7A6147", "#73589A", "#368DEB", "#D35E9E",
)  # fmt: skip
NAME_FONT, CAPTION_FONT = "fonts/fragment-clone-bold.otf", "fonts/fragment-clone-regular.otf"


def color_index(name: str) -> int:
    """Which of COLORS Fragment draws as the pill on the username's NFT image."""
    digest = hashlib.sha256(name.split(".")[0].encode()).digest()
    return int.from_bytes(digest[:4], "little") % len(COLORS)


def render(name: str) -> Image.Image:
    """Not a card(): the pill scales with the label and a caption sits below it."""
    canvas = background("image/tme", name)
    draw = ImageDraw.Draw(canvas)

    full = font_size_for_xheight(80, NAME_FONT)
    text, size, width = fit(draw, "@", name, "", NAME_FONT, full, u(1144), u(88))
    k = size / full
    pill(canvas, u(1124), width + u(198 * k), u(288 * k), u(68 * k), COLORS[color_index(name)])
    draw.text((SIZE // 2, u(1124 + 52 * k)), text, font=font(NAME_FONT, size), fill=WHITE, anchor="ms")

    cap_px = font_size_for_xheight(37.5, CAPTION_FONT)
    caption, cap_size, _ = fit(draw, "", name, ".t.me", CAPTION_FONT, cap_px, u(1320), u(40))
    draw.text((SIZE // 2, u(1408)), caption, font=font(CAPTION_FONT, cap_size), fill=GREY, anchor="ms")
    return canvas
