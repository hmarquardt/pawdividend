"""Deterministically generate PawDividend brand raster assets (1200x630 social card + icons).

Output: src/pawdividend/static/social-card.png (1200x630) and manifest icons.
No external assets, fonts or network access; the PNG bytes are stable for a given Pillow.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from pawdividend.config import PARENT_BRAND, STATIC_DIR

BACKGROUND = (14, 77, 69)
SURFACE = (246, 244, 238)
ACCENT = (194, 94, 0)
BANNER = (254, 243, 199)
BANNER_INK = (92, 51, 0)


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow fallback
        return ImageFont.load_default()


def _paw(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, fill: tuple[int, int, int]) -> None:
    r = int(34 * scale)
    for dx, dy in ((-1.15, -0.75), (0.0, -1.25), (1.15, -0.75)):
        x, y = cx + dx * 34 * scale, cy + dy * 34 * scale
        draw.ellipse((x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55), fill=fill)
    draw.ellipse((cx - 44 * scale, cy - 18 * scale, cx + 44 * scale, cy + 56 * scale), fill=fill)


def render_social_card(path: Path) -> None:
    width, height = 1200, 630
    image = Image.new("RGB", (width, height), BACKGROUND)
    draw = ImageDraw.Draw(image)
    # Left brand panel
    draw.rectangle((0, 0, 26, height), fill=ACCENT)
    _paw(draw, 130, 178, 1.35, SURFACE)
    draw.text((230, 104), "PawDividend", font=_font(88), fill=SURFACE)
    draw.text((234, 206), "Capped 1:1 sponsor matching for documented care needs",
              font=_font(30), fill=SURFACE)
    draw.text((60, 360), "Designated-need gifts  ·  sponsor match pool  ·  audited restricted ledger",
              font=_font(30), fill=(206, 226, 220))
    draw.text((60, 408), "Documented welfare rules with operator review, not marketing scores",
              font=_font(30), fill=(206, 226, 220))
    # Simulation banner
    draw.rectangle((60, 490, 1140, 566), fill=BANNER)
    draw.text((84, 512), "SIMULATED SANDBOX - no real payments, no official tax receipts",
              font=_font(30), fill=BANNER_INK)
    draw.text((60, 586), f"pawdividend.elasticbanana.com  ·  a project of {PARENT_BRAND}",
              font=_font(24), fill=(206, 226, 220))
    image.save(path, format="PNG", optimize=True)


def render_icon(path: Path, size: int) -> None:
    image = Image.new("RGBA", (size, size), BACKGROUND + (255,))
    draw = ImageDraw.Draw(image)
    _paw(draw, size // 2, int(size * 0.56), size / 200.0, SURFACE)
    image.save(path, format="PNG", optimize=True)


def main() -> None:
    card = STATIC_DIR / "social-card.png"
    render_social_card(card)
    icon_small = STATIC_DIR / "icon-192.png"
    icon_large = STATIC_DIR / "icon-512.png"
    render_icon(icon_small, 192)
    render_icon(icon_large, 512)
    with Image.open(card) as opened:
        assert opened.size == (1200, 630), opened.size
    print(f"social card {card.name}: {card.stat().st_size} bytes 1200x630")
    print(f"icons: {icon_small.name} {icon_small.stat().st_size} B, "
          f"{icon_large.name} {icon_large.stat().st_size} B")


if __name__ == "__main__":
    main()
