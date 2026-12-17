"""Phase 4: original editorial brand artwork for the 'Care, not popularity' redesign.

Generates, procedurally and deterministically (no external images, fonts or network):
  static/hero-cat.png        - black-cat hero illustration (fictional profile)
  static/demo_images/*.png   - 16 original animal profile illustrations (fictional)
  static/social-card.png     - 1200x630 open-graph card
  static/icon-192.png / icon-512.png - app icons
All artwork is original synthetic illustration, not photography of real animals.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from pawdividend.config import STATIC_DIR
from pawdividend.demo_data import reset_demo_database

NAVY = (16, 27, 46)
NAVY_DEEP = (10, 18, 32)
EMERALD = (16, 122, 92)
EMERALD_DEEP = (11, 84, 64)
MARIGOLD = (232, 163, 52)
CREAM = (247, 244, 236)
PAPER = (241, 238, 229)
INK = (20, 27, 38)
BLACK = (18, 20, 26)


def font(size: int, bold: bool = True):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Helvetica.ttc",
        "/Library/Fonts/Arial Bold.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def cat_face(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fur, eye, accent, collar=True, dog=False) -> None:
    if dog:
        # floppy ears
        draw.ellipse((cx - r * 1.35, cy - r * 0.55, cx - r * 0.55, cy + r * 0.75), fill=fur)
        draw.ellipse((cx + r * 0.55, cy - r * 0.55, cx + r * 1.35, cy + r * 0.75), fill=fur)
    else:
        # pointed ears
        draw.polygon([(cx - r * 0.92, cy - r * 0.35), (cx - r * 0.62, cy - r * 1.25), (cx - r * 0.18, cy - r * 0.72)], fill=fur)
        draw.polygon([(cx + r * 0.92, cy - r * 0.35), (cx + r * 0.62, cy - r * 1.25), (cx + r * 0.18, cy - r * 0.72)], fill=fur)
    draw.ellipse((cx - r, cy - r * 0.85, cx + r, cy + r * 0.95), fill=fur)
    # eyes
    for sign in (-1, 1):
        ex = cx + sign * r * 0.42
        ey = cy - r * 0.05
        if dog:
            draw.ellipse((ex - r * 0.13, ey - r * 0.14, ex + r * 0.13, ey + r * 0.14), fill=eye)
            draw.ellipse((ex - r * 0.05, ey - r * 0.10, ex + r * 0.02, ey - r * 0.02), fill=CREAM)
        else:
            draw.ellipse((ex - r * 0.20, ey - r * 0.13, ex + r * 0.20, ey + r * 0.13), fill=eye)
            draw.ellipse((ex - r * 0.045, ey - r * 0.14, ex + r * 0.045, ey + r * 0.14), fill=INK)
    # nose + mouth
    draw.polygon([(cx - r * 0.10, cy + r * 0.30), (cx + r * 0.10, cy + r * 0.30), (cx, cy + r * 0.44)], fill=accent)
    if not dog:
        for sign in (-1, 1):
            draw.line((cx + sign * r * 0.35, cy + r * 0.40, cx + sign * r * 1.15, cy + r * 0.30), fill=fur, width=max(2, r // 28))
            draw.line((cx + sign * r * 0.35, cy + r * 0.50, cx + sign * r * 1.15, cy + r * 0.58), fill=fur, width=max(2, r // 28))
    if collar:
        draw.arc((cx - r * 0.62, cy + r * 0.62, cx + r * 0.62, cy + r * 1.18), start=20, end=160, fill=EMERALD, width=max(4, r // 12))
        draw.ellipse((cx - r * 0.10, cy + r * 0.96, cx + r * 0.10, cy + r * 1.16), fill=MARIGOLD)


def render_hero(path: Path) -> None:
    w, h = 1600, 1050
    img = Image.new("RGB", (w, h), NAVY)
    d = ImageDraw.Draw(img)
    d.rectangle((0, h - 130, w, h), fill=NAVY_DEEP)
    d.ellipse((250, 130, 1350, 1230), fill=EMERALD_DEEP)
    # cat body
    d.ellipse((560, 470, 1080, 1080), fill=BLACK)
    d.polygon([(1010, 900), (1220, 980), (1130, 1040), (960, 1000)], fill=BLACK)  # tail
    cat_face(d, 820, 400, 235, BLACK, EMERALD, MARIGOLD)
    # marigold sun dot + film-edge marks (editorial framing)
    d.ellipse((1340, 120, 1440, 220), fill=MARIGOLD)
    for i in range(7):
        y = 90 + i * 130
        d.rectangle((60, y, 96, y + 70), fill=(30, 44, 66))
        d.rectangle((w - 96, y, w - 60, y + 70), fill=(30, 44, 66))
    img.save(path, optimize=True)


def render_portrait(path: Path, index: int, dog: bool, name: str) -> None:
    w, h = 640, 480
    bgs = [(NAVY, EMERALD, MARIGOLD, BLACK), (EMERALD_DEEP, CREAM, MARIGOLD, BLACK),
           (MARIGOLD, NAVY, CREAM, BLACK), (PAPER, EMERALD, MARIGOLD, INK),
           (NAVY, MARIGOLD, EMERALD, BLACK), (EMERALD, CREAM, NAVY, BLACK)]
    bg, eye, accent, fur = bgs[index % len(bgs)]
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    d.rectangle((0, h - 70, w, h), fill=NAVY_DEEP if bg != PAPER else (226, 221, 209))
    # simplified shoulders + face
    d.ellipse((150, 300, 490, 620), fill=fur)
    cat_face(d, 320, 210, 112, fur, eye, accent, dog=dog)
    img.save(path, optimize=True)


def render_social_card(path: Path) -> None:
    w, h = 1200, 630
    img = Image.new("RGB", (w, h), NAVY)
    d = ImageDraw.Draw(img)
    d.ellipse((800, 70, 1150, 480), fill=EMERALD_DEEP)
    d.ellipse((860, 300, 1090, 600), fill=BLACK)
    cat_face(d, 975, 235, 86, BLACK, EMERALD, MARIGOLD)
    d.rectangle((60, 150, 74, 420), fill=MARIGOLD)
    d.text((100, 150), "Care,", font=font(84), fill=CREAM)
    d.text((100, 250), "not popularity.", font=font(84), fill=MARIGOLD)
    d.text((100, 372), "PawDividend · sponsor-matched pet care", font=font(30, bold=False), fill=CREAM)
    d.rectangle((100, 490, 1090, 566), fill=CREAM)
    d.text((122, 512), "SIMULATED SANDBOX  ·  pawdividend.elasticbanana.com", font=font(26), fill=NAVY)
    img.save(path, optimize=True)


def render_icon(path: Path, size: int) -> None:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, size, size), fill=NAVY)
    s = size / 64.0
    cat_face(d, int(32 * s), int(31 * s), int(17 * s), BLACK, EMERALD, MARIGOLD, collar=True)
    d.ellipse((int(26 * s), int(40 * s), int(38 * s), int(49 * s)), fill=EMERALD)
    img.save(path, optimize=True)


def main() -> None:
    static = STATIC_DIR
    render_hero(static / "hero-cat.png")
    render_social_card(static / "social-card.png")
    render_icon(static / "icon-192.png", 192)
    render_icon(static / "icon-512.png", 512)

    species: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        seed = Path(tmp) / "seed.db"
        reset_demo_database(seed)
        import sqlite3
        conn = sqlite3.connect(str(seed))
        for filename, sp in conn.execute("SELECT image_filename, species FROM animals WHERE image_filename IS NOT NULL"):
            if filename:
                species[filename] = (sp or "Cat")
        conn.close()
    portraits = sorted((static / "demo_images").glob("pet_*.png"))
    for i, path in enumerate(portraits):
        dog = species.get(path.name, "Dog") == "Dog"
        render_portrait(path, i, dog, path.stem)
    print(json.dumps({"hero_bytes": (static / "hero-cat.png").stat().st_size,
                      "portraits": len(portraits),
                      "social_sha256": hashlib.sha256((static / "social-card.png").read_bytes()).hexdigest()[:16]}))


if __name__ == "__main__":
    main()
