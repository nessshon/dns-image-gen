import math
from functools import cache
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFont

from ..common import ASSETS, SIZE, WHITE, elide, font
from ..image.tme import color_index

# Telegram Android draws this background 198 dp tall; the preview is 1000x500, a 396 dp wide screen
W, H = SIZE, SIZE // 2
DP = H / 198
W_DP = W / DP

# center, edge, pattern, text of the Telegram gift backdrop whose center or edge is nearest (CIELAB ΔE76)
# to each Fragment NFT color, in image.tme.COLORS order
BACKDROPS = (
    ("#95B457", "#3D9755", "#046B06", "#C2EFBE"),  # #66A14D Malachite
    ("#6BA97C", "#3E7970", "#0B4833", "#D8F5E5"),  # #288576 Pine Green
    ("#A980F3", "#5B62D8", "#3722AB", "#D8D8FF"),  # #5863D1 Electric Indigo
    ("#537991", "#416479", "#031B29", "#C2DCEE"),  # #377E8A Indigo Dye
    ("#C2AF64", "#887E45", "#594C04", "#F5EBBC"),  # #998655 Light Olive
    ("#CA70C6", "#9662D4", "#620FB4", "#EBCEFF"),  # #8D66E3 Electric Purple
    ("#363738", "#0E0F0F", "#6C6868", "#8C8F91"),  # #111518 Black
    ("#97A2AC", "#63727C", "#334552", "#DFE4E8"),  # #6F7D8A Steel Grey
    ("#A35E66", "#6D414A", "#340307", "#E7BCC0"),  # #984D4B Burgundy
    ("#DA896B", "#C4654F", "#891200", "#FFD9D2"),  # #D47650 Coral Red
    ("#F05F4F", "#C43949", "#690009", "#FFB7A6"),  # #E06054 Fire Engine
    ("#CA70C6", "#9662D4", "#620FB4", "#EBCEFF"),  # #BD66DA Electric Purple
    ("#78C585", "#42A171", "#006532", "#B9F9D9"),  # #3BA76E Emerald
    ("#5ABEA6", "#3D95BA", "#02648D", "#B6EFFF"),  # #14ACB9 Pacific Cyan
    ("#95B457", "#3D9755", "#046B06", "#C2EFBE"),  # #43A34E Malachite
    ("#DAB345", "#B1802A", "#7A3100", "#FFEDC7"),  # #C49A3F Amber
    ("#A46E58", "#74443B", "#3E0A02", "#E4B6AC"),  # #7A6147 Chocolate
    ("#9D74C1", "#794DA0", "#3E0A6B", "#E0BDFE"),  # #73589A Grape
    ("#7596F9", "#6862E4", "#2828BC", "#CFDDFF"),  # #368DEB Neon Blue
    ("#E36692", "#C9497C", "#750230", "#FFD6E6"),  # #D35E9E Mexican Pink
)  # fmt: skip

# Telegram Android's sheet layout: x, y, size in dp on a 360 dp screen, drawn PATTERN_LIFT dp higher;
# kind 0 is a sparkle, the rest are icons. Sizes, offsets and alphas below are Telegram's too.
PATTERN = (
    (150, 22, 7, 0), (210, 22, 7, 0), (120, 35, 6, 0), (240, 35, 6, 0), (181, 42, 20, 1), (114, 56, 17, 2),
    (246, 56, 17, 3), (15, 59, 15, 3), (80, 59, 6, 0), (280, 58, 6, 0), (339, 60, 15, 4), (66, 80, 15, 4),
    (297, 83, 17, 2), (62, 118, 17, 3), (299, 124, 18, 1), (45, 129, 6, 0), (316, 130, 6, 0), (27, 152, 13, 1),
    (85, 148, 6, 0), (276, 148, 6, 0), (348, 152, 14, 4), (83, 168, 17, 4), (277, 170, 15, 2), (179, 180, 15, 3),
)  # fmt: skip
PATTERN_LIFT = 13.33
ICONS = {1: "gram", 2: "crown", 3: "plane", 4: "star"}
GRAM_SCALE = 1.26
TEXT_SPARKLES = ((0, 11.2, 11, 6), (1, -30.5, 11, 6))  # left or right end of the name, dx, dy, size in dp
SPARKLE_ALPHA = 51 / 255

NAME_SP, NAME_MIN_SP, NAME_TOP = 38.9, 20, 61.9
NAME_TOP_EM = 2289 / 2000  # head.yMax of the font file in Telegram's APK
CAPTION_SP, CAPTION_TOP, CAPTION_TOP_EM = 14, 122.4, 2163 / 2048
CAPTION = "Collectible username"

SS = 4  # supersampling for sparkles, ImageDraw cannot antialias


def dp(v: float) -> float:
    return v * DP


@cache
def _name_font(px: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(ASSETS / "fonts/google-sans-flex.ttf"), px)
    f.set_variation_by_axes([40, 100, 700, 0, 0])  # opsz, wdth, wght, ROND, slnt of the instance in Telegram's APK
    return f


@cache
def _icon(kind: int, size: int) -> Image.Image:
    return Image.open(ASSETS / f"preview/tme/{ICONS[kind]}.png").resize((size, size), Image.Resampling.LANCZOS)


@cache
def _gradient_mask() -> Image.Image:
    """Android's RadialGradient as Telegram scales it: radius W/2 across, 110 dp down, centered 94 dp from the top."""
    rx, ry, cx, cy = W / 2, dp(110), W / 2, dp(94)
    mask = Image.new("L", (W, H))
    distance = (math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry) for y in range(H) for x in range(W))
    mask.putdata([min(255, round(255 * d)) for d in distance])
    return mask


def _sparkle(canvas: Image.Image, x: float, y: float, r: float, alpha: float) -> None:
    """Telegram's four-point star of quadratic curves."""
    left, top = math.floor(x - r) - 2, math.floor(y - r) - 2
    size = math.ceil(2 * r) + 5
    f = 0.084 * r
    tips = ((x, y - r), (x + r, y), (x, y + r), (x - r, y), (x, y - r))
    controls = ((x + f, y - f), (x + f, y + f), (x - f, y + f), (x - f, y - f))
    points = []
    for (x0, y0), (cx, cy), (x1, y1) in zip(tips, controls, tips[1:]):
        for i in range(8):
            t = i / 8
            px = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1
            py = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
            points.append(((px - left) * SS, (py - top) * SS))
    tile = Image.new("L", (size * SS, size * SS))
    ImageDraw.Draw(tile).polygon(points, fill=round(255 * alpha))
    canvas.paste(WHITE, (left, top), tile.resize((size, size), Image.Resampling.LANCZOS))


class _Layout(NamedTuple):
    font: ImageFont.FreeTypeFont
    label: str
    left: float
    right: float
    baseline: float
    k_top: float
    box: tuple[float, float, float, float]


def _layout(name: str) -> _Layout:
    """Telegram shrinks the name to fit; past the smallest size the middle is elided, as on the cards."""
    max_w = dp(W_DP - 64)
    full = _name_font(round(dp(NAME_SP)))
    px, width = full.size, full.getlength("@" + name)
    if width > max_w:
        px, smallest = math.floor(dp(NAME_SP * max_w / width)), math.floor(dp(NAME_MIN_SP))
        px = max(px, smallest)
        # the width is not quite proportional to the size, so each size is measured
        while px > smallest and _name_font(px).getlength("@" + name) > max_w:
            px -= 1
    f = _name_font(px)
    label = elide("@", name, "", f.getlength, max_w)
    k, k_full = -f.getbbox("k", anchor="ls")[1], -full.getbbox("k", anchor="ls")[1]
    # a shrunk name keeps the top of its "k" where the full size had it
    baseline = dp(NAME_TOP + NAME_TOP_EM * NAME_SP) - k_full + k
    width = f.getlength(label)
    left = (W - width) / 2
    x0, y0, x1, y1 = f.getbbox(label, anchor="ls")
    box = (left + x0 - dp(4), baseline + y0 - dp(4), left + x1 + dp(4), baseline + y1 + dp(4))
    return _Layout(f, label, left, left + width, baseline, baseline - k, box)


def render(name: str) -> Image.Image:
    center, edge, pattern_color, text_color = BACKDROPS[color_index(name)]
    canvas = Image.composite(Image.new("RGB", (W, H), edge), Image.new("RGB", (W, H), center), _gradient_mask())
    lay = _layout(name)
    bl, bt, br, bb = lay.box
    offset = (W_DP - 360) / 2
    for x, y, size, kind in PATTERN:
        cx, cy, r = dp(x + offset), dp(y - PATTERN_LIFT), dp(size) / 2
        if cx + r > bl and cx - r < br and cy + r > bt and cy - r < bb:
            continue
        fade = 1 - min(max(((abs(x - 180) / 180) - 0.55) / 0.45, 0), 1) * 0.55
        if kind == 0:
            _sparkle(canvas, cx, cy, r, fade * SPARKLE_ALPHA)
            continue
        r *= GRAM_SCALE if kind == 1 else 1
        mask = _icon(kind, round(2 * r)).point([int(a * fade * 68 // 255) for a in range(256)])
        canvas.paste(pattern_color, (round(cx - r), round(cy - r)), mask)

    draw = ImageDraw.Draw(canvas)
    f = lay.font
    draw.text((lay.left, lay.baseline + round(f.size * 0.0375)), "@", font=f, fill=WHITE, anchor="ls")
    draw.text((lay.left + f.getlength("@"), lay.baseline), lay.label[1:], font=f, fill=WHITE, anchor="ls")
    caption = font("fonts/roboto-regular.ttf", round(dp(CAPTION_SP)))
    caption_y = dp(CAPTION_TOP + CAPTION_TOP_EM * CAPTION_SP)
    draw.text((W / 2, caption_y), CAPTION, font=caption, fill=text_color, anchor="ms")
    for side, dx, dy, d in TEXT_SPARKLES:
        _sparkle(canvas, (lay.right if side else lay.left) + dp(dx), lay.k_top - dp(dy), dp(d) / 2, SPARKLE_ALPHA)
    return canvas
