#!/usr/bin/env python3
"""Render the published brand images from the originals in assets/brand/.

Reads the three 1024x1024 icons and the hero still, writes WebP icons at
512, 256, and 128, the hero at 1920 and 960, the PNG favicons at 32 and
180, and the 1200x630 social card. Run from the repository root:

    python3 -I scripts/brand-images.py

The originals never enter the published directory.
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    print("Pillow is not installed: python3 -m pip install pillow", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "assets" / "brand"
OUT = ROOT / "public" / "brand"

ICONS = ("runedeck", "runeseer", "runewright")
ICON_SIZES = (512, 256, 128)
HERO_WIDTHS = (1920, 960)
WEBP_QUALITY = 82


def report(path: Path) -> None:
    print(f"{path.relative_to(ROOT)}  {path.stat().st_size / 1024:.1f}K")


def write_webp(image: Image.Image, path: Path) -> None:
    image.save(path, "WEBP", quality=WEBP_QUALITY, method=6)
    report(path)


def icons() -> None:
    for name in ICONS:
        source = Image.open(SOURCE / f"{name}.jpg").convert("RGB")
        print(f"{name}.jpg {source.width}x{source.height}")
        for size in ICON_SIZES:
            scaled = source.resize((size, size), Image.LANCZOS)
            write_webp(scaled, OUT / f"{name}-{size}.webp")


def hero() -> Image.Image:
    source = Image.open(SOURCE / "hero.jpg").convert("RGB")
    print(f"hero.jpg {source.width}x{source.height}")
    for width in HERO_WIDTHS:
        height = round(source.height * width / source.width)
        scaled = source.resize((width, height), Image.LANCZOS)
        write_webp(scaled, OUT / f"hero-{width}.webp")
    return source


def favicons() -> None:
    source = Image.open(SOURCE / "runedeck.jpg").convert("RGB")
    for size in (32, 180):
        scaled = source.resize((size, size), Image.LANCZOS)
        path = OUT / f"favicon-{size}.png"
        scaled.save(path, "PNG", optimize=True)
        report(path)


def social_card(hero_source: Image.Image) -> None:
    """Crop the hero to 1200x630 and set the three icons on the stone."""
    width, height = 1200, 630
    scale = max(width / hero_source.width, height / hero_source.height)
    scaled = hero_source.resize(
        (round(hero_source.width * scale), round(hero_source.height * scale)),
        Image.LANCZOS,
    )
    left = (scaled.width - width) // 2
    top = (scaled.height - height) // 2
    card = scaled.crop((left, top, left + width, top + height))
    shade = Image.new("RGBA", card.size, (0, 0, 0, 0))
    ImageDraw.Draw(shade).rectangle((0, 0, width, height), fill=(8, 10, 12, 150))
    card = Image.alpha_composite(card.convert("RGBA"), shade)
    icon = 236
    gap = 56
    row = 3 * icon + 2 * gap
    x = (width - row) // 2
    y = (height - icon) // 2
    for name in ICONS:
        tile = Image.open(SOURCE / f"{name}.jpg").convert("RGBA")
        tile = tile.resize((icon, icon), Image.LANCZOS)
        card.alpha_composite(tile, (x, y))
        x += icon + gap
    path = OUT / "og.png"
    card.convert("RGB").save(path, "PNG", optimize=True)
    report(path)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    icons()
    favicons()
    social_card(hero())
    return 0


if __name__ == "__main__":
    sys.exit(main())
