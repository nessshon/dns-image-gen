import io
from collections.abc import Callable
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ASSETS = Path(__file__).parent.parent / "assets"
SIZE = 1000
DESIGN = 1500
PREVIEW_CY = 375  # the middle of a 1000x500 preview, in design units

WHITE, BLACK, DARK, GREY = (255, 255, 255), (0, 0, 0), (45, 45, 50), (125, 140, 154)
SHADOW = ((20, 95, 12), (16, 6, 4))  # opacity, blur, y-offset

WHITE_CARD = dict(
    px=135, max_w=1148, min_px=59, pad=176, height=337, radius=106,
    fill=WHITE, ink=BLACK, shadow=True, lift=12,
)  # fmt: skip


def u(v: float) -> float:
    return v * SIZE / DESIGN


@cache
def asset(path: str) -> Image.Image:
    return Image.open(ASSETS / path).convert("RGB")


@cache
def font(path: str, px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(ASSETS / path), px)


@cache
def _rules(folder: str) -> tuple[str, ...]:
    """Background filenames are the length rules that select them."""
    return tuple(sorted(p.stem for p in (ASSETS / folder).glob("*.webp")))


def _matches(rule: str, n: int) -> bool:
    if rule in ("2n", "2n+1"):
        return n % 2 == (rule == "2n+1")
    if rule.endswith("+"):
        return n >= int(rule[:-1])
    low, _, high = rule.partition("-")
    return int(low) <= n <= int(high or low)


def background(folder: str, name: str) -> Image.Image:
    length = max(len(name.split(".")[0].encode()), 1)
    rule = next(r for r in _rules(folder) if _matches(r, length))
    return asset(f"{folder}/{rule}.webp").copy()


@cache
def font_size_for_xheight(xh: float, path: str) -> int:
    _, top, _, bottom = font(path, 200).getbbox("x")
    return round(u(xh) * 200 / (bottom - top))


def fit(
    draw: ImageDraw.ImageDraw,
    prefix: str,
    name: str,
    suffix: str,
    path: str,
    px: float,
    max_w: float,
    min_px: float,
) -> tuple[str, int, float]:
    """Shrinks the label until it fits, then elides the middle of the name."""

    def w(text: str, size: int) -> float:
        return draw.textlength(text, font(path, size))

    label = prefix + name + suffix
    while w(label, round(px)) > max_w and px > min_px:
        px -= u(6)  # fractional, or the shrink drifts from the design at other SIZEs
    size = round(px)
    label = elide(prefix, name, suffix, lambda text: w(text, size), max_w)
    return label, size, w(label, size)


def elide(prefix: str, name: str, suffix: str, width: Callable[[str], float], max_w: float) -> str:
    """Replaces the middle of the name with "..." until the label fits."""
    label = prefix + name + suffix
    if width(label) <= max_w:
        return label
    for keep in range(len(name) - 1, 0, -1):
        label = prefix + name[: (keep + 1) // 2] + "..." + name[len(name) - keep // 2 :] + suffix
        if width(label) <= max_w:
            return label
    return prefix + "..." + suffix


def _pill_mask(w: int, h: int, radius: int) -> Image.Image:
    """ImageDraw cannot antialias, hence the 2x pass. Caching by w would never hit."""
    ss = 2
    mask = Image.new("L", (w * ss, h * ss))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius=radius * ss, fill=255)
    return mask.resize((w, h), Image.Resampling.LANCZOS)


def pill(
    canvas: Image.Image,
    cy: float,
    width: float,
    height: float,
    radius: float,
    fill: tuple | str,
    shadow: bool = False,
) -> None:
    h, r = round(height), round(radius)
    w = max(round(width), 2 * r)
    x, y = SIZE // 2 - w // 2, round(cy) - h // 2
    mask = _pill_mask(w, h, r)
    for opacity, blur, dy in SHADOW if shadow else ():
        margin = round(3 * u(blur))
        spread = Image.new("L", (w + 2 * margin, h + 2 * margin))
        spread.paste(mask, (margin, margin))
        spread = spread.filter(ImageFilter.GaussianBlur(u(blur))).point(lambda a: a * opacity // 255)
        canvas.paste(BLACK, (x - margin, y - margin + round(u(dy))), spread)
    canvas.paste(fill, (x, y), mask)


def line(draw: ImageDraw.ImageDraw, cy: float, text: str, path: str, px: int, fill: tuple) -> None:
    """Centers on the x-height, the way the pill is centered — not on the baseline."""
    draw.text((SIZE // 2, cy + px * (1 / 2 - 1 / 4.5)), text, font=font(path, px), fill=fill, anchor="ms")


def card(
    canvas: Image.Image,
    name: str,
    *,
    path: str,
    cy: float,
    px: int,
    max_w: float,
    min_px: float,
    pad: float,
    height: float,
    radius: float,
    fill: tuple | str,
    ink: tuple,
    prefix: str = "",
    suffix: str = "",
    shadow: bool = False,
    lift: float = 0,
) -> Image.Image:
    draw = ImageDraw.Draw(canvas)
    text, size, width = fit(draw, prefix, name, suffix, path, u(px), u(max_w), u(min_px))
    pill(canvas, u(cy - lift), width + u(pad), u(height), u(radius), fill, shadow)
    line(draw, u(cy), text, path, size, ink)
    return canvas


def encode(image: Image.Image, fmt: str) -> bytes:
    out = io.BytesIO()
    if fmt == "png":
        image.save(out, "PNG")
    else:
        # method 2 encodes twice as fast as the default 4 for the same bytes; quality above 90
        # only reproduces the dithering in the backgrounds, invisible and 3x the size
        image.save(out, "WEBP", quality=90, method=2)
    return out.getvalue()
