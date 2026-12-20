import asyncio
import re
from concurrent.futures import ThreadPoolExecutor
from types import ModuleType

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response

from .render.common import encode
from .render.image import gg as image_gg
from .render.image import gram as image_gram
from .render.image import tme as image_tme
from .render.image import ton as image_ton
from .render.preview import gg as preview_gg
from .render.preview import gram as preview_gram
from .render.preview import tme as preview_tme
from .render.preview import ton as preview_ton

app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)

POOL = ThreadPoolExecutor(4)
STYLES = {
    "image": {"t.me": image_tme, "gram": image_gram, "ton": image_ton, "gg": image_gg},
    "preview": {"t.me": preview_tme, "gram": preview_gram, "ton": preview_ton, "gg": preview_gg},
}
FORMATS = {"webp": "image/webp", "png": "image/png"}
LABEL = re.compile(r"^[a-z0-9]([a-z0-9_-]*[a-z0-9])?$")


def _validate(name: str) -> str:
    if not 1 <= len(name) <= 126:
        raise ValueError("name must be 1-126 characters")
    for label in name.split("."):
        if not LABEL.fullmatch(label):
            raise ValueError("each label must use a-z, 0-9, - and _, and start and end with a letter or digit")
    return name


def _parse(kind: str, filename: str) -> tuple[ModuleType, str, str]:
    domain, dot, fmt = filename.rpartition(".")
    if not dot or fmt not in FORMATS:
        raise HTTPException(status_code=404, detail="the url must end in .webp or .png")
    styles = STYLES[kind]
    tld = next((t for t in styles if domain.endswith(f".{t}")), "ton")
    name = domain[: -len(tld) - 1] if domain.endswith(f".{tld}") else domain
    try:
        name = _validate(name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"invalid .{tld} name: {e}") from None
    return styles[tld], name, fmt


async def _respond(style: ModuleType, name: str, fmt: str) -> Response:
    body = await asyncio.get_running_loop().run_in_executor(POOL, lambda: encode(style.render(name), fmt))
    return Response(
        body,
        media_type=FORMATS[fmt],
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/health")
def health() -> Response:
    return Response(status_code=204)


@app.get("/image/{filename}")
async def image(filename: str) -> Response:
    return await _respond(*_parse("image", filename))


@app.get("/preview/{filename}")
async def preview(filename: str) -> Response:
    return await _respond(*_parse("preview", filename))


@app.get("/{filename}")
async def bare(filename: str) -> Response:
    if not filename.endswith(".webp"):
        raise HTTPException(status_code=404, detail="the url must end in .webp")
    return await _respond(*_parse("image", filename))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
