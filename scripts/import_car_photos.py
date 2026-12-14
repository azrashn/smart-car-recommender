#!/usr/bin/env python3
"""Import car photos into the catalogue (app/static/img/cars + manifest.json).

Name each source file after the model slug (brand-model, lower case, no spaces), e.g.
`hyundai-i20.jpg`, `toyota-corolla-cross.png`. The script resizes to 800 px wide JPEG
(about 60-120 KB), writes it to app/static/img/cars/ and records it in manifest.json together
with the credit text. Run with --list to print the slugs the catalogue knows about.

    python scripts/import_car_photos.py ~/Downloads/cars --credit "Foto: Wikimedia Commons, CC BY-SA 4.0"
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "vehicles.csv"
OUT_DIR = ROOT / "app" / "static" / "img" / "cars"
MANIFEST = OUT_DIR / "manifest.json"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def slugify(text: str) -> str:
    """Same rule as modelSlug() in app/static/js/catalog.js."""
    text = text.lower().replace("ı", "i")
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def catalogue_slugs() -> dict[str, str]:
    with CSV_PATH.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return {slugify(f"{r['brand']} {r['model']}"): f"{r['brand']} {r['model']}" for r in rows}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "folder", nargs="?", type=Path, help="folder with photos named <slug>.<ext>"
    )
    parser.add_argument(
        "--credit", default="", help="credit/licence text stored for every imported photo"
    )
    parser.add_argument(
        "--list", action="store_true", help="print the model slugs in the catalogue and exit"
    )
    args = parser.parse_args()

    slugs = catalogue_slugs()
    if args.list:
        for slug in sorted(slugs):
            print(f"{slug}\t{slugs[slug]}")
        return 0
    if not args.folder or not args.folder.is_dir():
        parser.error("give the folder that contains the photos")
    if not args.credit.strip():
        parser.error("--credit is required (author and licence, or the source of the photo)")

    from PIL import Image  # imported late so --list works without Pillow

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = (
        json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {"images": {}}
    )
    manifest.setdefault("images", {})
    imported, skipped = 0, []
    for path in sorted(args.folder.iterdir()):
        if path.suffix.lower() not in EXTENSIONS:
            continue
        slug = path.stem.lower()
        if slug not in slugs:
            skipped.append(path.name)
            continue
        with Image.open(path) as image:
            image = image.convert("RGB")
            if image.width > 800:
                image = image.resize((800, round(image.height * 800 / image.width)), Image.LANCZOS)
            image.save(OUT_DIR / f"{slug}.jpg", "JPEG", quality=80, optimize=True, progressive=True)
        manifest["images"][slug] = {"file": f"{slug}.jpg", "credit": args.credit.strip()}
        imported += 1
    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"imported {imported} photo(s)")
    if skipped:
        print("skipped (name is not a catalogue slug; see --list):", ", ".join(skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
