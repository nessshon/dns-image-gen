# DNS Image Gen

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

Image generator for TON DNS, GRAM, Getgems domains and Telegram usernames. Give it a domain — it returns a square card or a wide banner in the matching style, as WebP or PNG.

## Preview

Cards, 1000×1000:

<p>
  <img src="https://dns-img.ness.uz/image/ness.ton.webp" width="200" alt="ness.ton">
  <img src="https://dns-img.ness.uz/image/ness.gram.webp" width="200" alt="ness.gram">
  <img src="https://dns-img.ness.uz/image/ness.gg.webp" width="200" alt="ness.gg">
  <img src="https://dns-img.ness.uz/image/ness.t.me.webp" width="200" alt="ness.t.me">
</p>

Banners, 1000×500:

<p>
  <img src="https://dns-img.ness.uz/preview/ness.ton.webp" width="400" alt="ness.ton">
  <img src="https://dns-img.ness.uz/preview/ness.gram.webp" width="400" alt="ness.gram">
  <img src="https://dns-img.ness.uz/preview/ness.gg.webp" width="400" alt="ness.gg">
  <img src="https://dns-img.ness.uz/preview/ness.t.me.webp" width="400" alt="ness.t.me">
</p>

## API

```http
GET /image/{domain}.{webp|png}
GET /preview/{domain}.{webp|png}
```

`/image` returns a 1000×1000 card, `/preview` a 1000×500 banner. The domain suffix picks the style: `.ton`, `.gram`, `.gg` or `.t.me`; a domain without one is drawn as `.ton`. Subdomains work too.

```http
GET /image/ness.ton.webp
GET /image/shon.ness.t.me.png
GET /preview/ness.t.me.webp
```

`GET /{domain}.webp` returns the same image as `/image`. Images are cached for a day.

## Run

```bash
docker compose up -d
```

Or without Docker:

```bash
pip install -r requirements.txt
python -m app
```

Available at `http://127.0.0.1:8000`.

## License

This repository is distributed under the [MIT License](LICENSE). Fonts have their own licenses.
