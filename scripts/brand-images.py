#!/usr/bin/env python3
"""Render the published brand images from the originals in runedeck/brand.

Sources, in a checkout of the private runedeck/brand repository.
marks/rune/final/ holds the four ᚱᚢᚾᛖ slabs (raidho, uruz, naudiz, ehwaz)
and the rune row with the four side by side. marks/rune/final/web/ holds the
PNG favicons cut from a tight crop of the ᚱ slab. marks/agents/ holds the
runeseer (ᛈ, violet) and runewright (ᚲ, amber) slabs.

Output, all into public/brand/:

- rune-row-{1600,800,400}.webp: the homepage hero, cropped to the slabs.
- {raidho,uruz,naudiz,ehwaz}-{512,256,128}.webp: one slab each.
- {runeseer,runewright}-{512,256,128}.webp: the agent slabs.
- mark-128.webp: the header mark, the ᚱ favicon slab as WebP.
- favicon-32.png and favicon-180.png: copied as given.
- og.png: the 1200x630 social card, the row above the two agent slabs.

Every image is flattened onto the site background #0b0d10, so the black
around a slab never shows as a darker square on the page. Files already in
public/brand/ that this run did not write are removed. Run from the
repository root, with the path to the brand checkout. It defaults to a
brand/ directory beside this repository:

    uv run --with pillow python -I scripts/brand-images.py [path/to/brand]

The originals stay in the brand repository and never enter this one.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

try:
    from PIL import Image, ImageChops
except ImportError:  # pragma: no cover
    print("Pillow is not installed: uv run --with pillow python -I scripts/brand-images.py", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent
BRAND = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else ROOT.parent / "brand"
SOURCE = BRAND / "marks"
OUT = ROOT / "public" / "brand"

# --bg in public/shared/tokens.css
STONE = (11, 13, 16)
RUNES = ("raidho", "uruz", "naudiz", "ehwaz")
AGENTS = ("runeseer", "runewright")
SLAB_SIZES = (512, 256, 128)
ROW_WIDTHS = (1600, 800, 400)
ROW_MARGIN = 32
WEBP_QUALITY = 82
OG_LIMIT = 250 * 1024
LANCZOS = Image.Resampling.LANCZOS

written: set[Path] = set()


def report(path: Path) -> None:
    written.add(path)
    print(f"{path.relative_to(ROOT)}  {path.stat().st_size / 1024:.1f}K")


def flatten(image: Image.Image) -> Image.Image:
    """Put the image on the stone background.

    Transparent pixels take the background. A pixel darker than the
    background is lifted to it, so the black around a slab blends into the
    page instead of printing a darker square.
    """
    rgba = image.convert("RGBA")
    canvas = Image.new("RGBA", rgba.size, STONE + (255,))
    flat = Image.alpha_composite(canvas, rgba).convert("RGB")
    return ImageChops.lighter(flat, Image.new("RGB", flat.size, STONE))


def load(relative: str) -> Image.Image:
    source = Image.open(SOURCE / relative)
    print(f"{relative} {source.width}x{source.height} {source.mode}")
    return flatten(source)


def write_webp(image: Image.Image, path: Path) -> None:
    image.save(path, "WEBP", quality=WEBP_QUALITY, method=6)
    report(path)


def slabs() -> dict[str, Image.Image]:
    images = {}
    for folder, names in (("rune/final", RUNES), ("agents", AGENTS)):
        for name in names:
            image = load(f"{folder}/{name}.png")
            images[name] = image
            for size in SLAB_SIZES:
                write_webp(image.resize((size, size), LANCZOS), OUT / f"{name}-{size}.webp")
    return images


def rune_row() -> Image.Image:
    """Crop the row to the slabs plus a margin, then write the hero widths."""
    source = load("rune/final/rune-row.png")
    gray = source.convert("L")
    bbox = gray.point(lambda v: 255 if v > 40 else 0).getbbox()
    left, top, right, bottom = bbox
    crop = source.crop((
        max(0, left - ROW_MARGIN),
        max(0, top - ROW_MARGIN),
        min(source.width, right + ROW_MARGIN),
        min(source.height, bottom + ROW_MARGIN),
    ))
    print(f"rune row crop {crop.width}x{crop.height}")
    for width in ROW_WIDTHS:
        height = round(crop.height * width / crop.width)
        write_webp(crop.resize((width, height), LANCZOS), OUT / f"rune-row-{width}.webp")
    return crop


def favicons() -> None:
    for size in (32, 180):
        path = OUT / f"favicon-{size}.png"
        shutil.copyfile(SOURCE / "rune" / "final" / "web" / f"favicon-{size}.png", path)
        report(path)
    mark = load("rune/final/web/favicon-180.png")
    write_webp(mark.resize((128, 128), LANCZOS), OUT / "mark-128.webp")


def social_card(row: Image.Image, images: dict[str, Image.Image]) -> None:
    """The rune row above the two agent slabs, on the stone background."""
    width, height = 1200, 630
    card = Image.new("RGB", (width, height), STONE)
    row_width = 1080
    row_height = round(row.height * row_width / row.width)
    icon, gap, space = 196, 72, 44
    top = (height - (row_height + space + icon)) // 2
    card.paste(row.resize((row_width, row_height), LANCZOS), ((width - row_width) // 2, top))
    x = (width - (2 * icon + gap)) // 2
    y = top + row_height + space
    for name in AGENTS:
        card.paste(images[name].resize((icon, icon), LANCZOS), (x, y))
        x += icon + gap
    path = OUT / "og.png"
    # 256 colours with dithering keeps the card well under the size limit
    card.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(
        path, "PNG", optimize=True
    )
    report(path)
    if path.stat().st_size > OG_LIMIT:
        raise SystemExit(f"{path.relative_to(ROOT)} is over {OG_LIMIT // 1024} KB")


def prune() -> None:
    for path in sorted(OUT.iterdir()):
        if path.is_file() and path not in written:
            path.unlink()
            print(f"removed {path.relative_to(ROOT)}")


def main() -> int:
    if not SOURCE.is_dir():
        print(f"no brand checkout at {BRAND}: pass the path to runedeck/brand", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    images = slabs()
    row = rune_row()
    favicons()
    social_card(row, images)
    prune()
    return 0


if __name__ == "__main__":
    sys.exit(main())
