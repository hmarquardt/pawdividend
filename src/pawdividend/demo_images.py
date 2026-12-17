"""Deterministic local generator for fictional PawDividend pet portrait assets (zero competition images)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from aifurgood.config import RESEARCH_DIR
from aifurgood.governance import utc_now_iso
from pawdividend.config import DEMO_IMAGES_DIR

DEMO_PORTRAIT_SPECS: list[dict[str, Any]] = [
    {"filename": "pet_01_bintang.png", "species": "Dog", "bg": (228, 240, 232), "coat": (184, 128, 76), "accent": (92, 58, 32), "ear": "floppy"},
    {"filename": "pet_02_mochi.png", "species": "Cat", "bg": (244, 232, 224), "coat": (236, 178, 108), "accent": (166, 98, 42), "ear": "pointed"},
    {"filename": "pet_03_kopi.png", "species": "Dog", "bg": (224, 234, 246), "coat": (86, 62, 48), "accent": (212, 184, 152), "ear": "pointed"},
    {"filename": "pet_04_kuih.png", "species": "Cat", "bg": (238, 242, 226), "coat": (118, 122, 132), "accent": (242, 242, 245), "ear": "pointed"},
    {"filename": "pet_05_durian.png", "species": "Dog", "bg": (245, 236, 214), "coat": (152, 110, 68), "accent": (64, 46, 30), "ear": "floppy"},
    {"filename": "pet_06_santan.png", "species": "Cat", "bg": (232, 238, 245), "coat": (238, 236, 230), "accent": (146, 116, 96), "ear": "pointed"},
    {"filename": "pet_07_ciku.png", "species": "Dog", "bg": (236, 228, 242), "coat": (126, 86, 56), "accent": (232, 212, 186), "ear": "floppy"},
    {"filename": "pet_08_laksa.png", "species": "Cat", "bg": (242, 228, 230), "coat": (58, 56, 62), "accent": (222, 166, 84), "ear": "pointed"},
    {"filename": "pet_09_teko.png", "species": "Dog", "bg": (220, 238, 236), "coat": (196, 146, 88), "accent": (78, 52, 34), "ear": "pointed"},
    {"filename": "pet_10_pandan.png", "species": "Cat", "bg": (224, 244, 228), "coat": (148, 136, 118), "accent": (88, 76, 64), "ear": "pointed"},
    {"filename": "pet_11_milo.png", "species": "Dog", "bg": (242, 234, 226), "coat": (104, 72, 48), "accent": (224, 198, 162), "ear": "floppy"},
    {"filename": "pet_12_kaya.png", "species": "Cat", "bg": (246, 240, 218), "coat": (214, 152, 82), "accent": (248, 244, 236), "ear": "pointed"},
    {"filename": "pet_13_serai.png", "species": "Dog", "bg": (230, 236, 244), "coat": (164, 142, 120), "accent": (74, 60, 50), "ear": "floppy"},
    {"filename": "pet_14_halia.png", "species": "Cat", "bg": (244, 230, 218), "coat": (192, 108, 62), "accent": (248, 234, 216), "ear": "pointed"},
    {"filename": "pet_15_rotiboy.png", "species": "Dog", "bg": (236, 240, 230), "coat": (136, 98, 64), "accent": (54, 40, 28), "ear": "floppy"},
    {"filename": "pet_16_kelapa.png", "species": "Cat", "bg": (228, 236, 242), "coat": (82, 92, 104), "accent": (232, 236, 242), "ear": "pointed"},
]


def _draw_pet_portrait(spec: dict[str, Any], out_path: Path) -> None:
    size = 400
    img = Image.new("RGB", (size, size), spec["bg"])
    draw = ImageDraw.Draw(img)

    # Soft studio floor and backdrop frame
    draw.ellipse([36, 250, 364, 420], fill=tuple(max(0, c - 18) for c in spec["bg"]))
    coat = spec["coat"]
    accent = spec["accent"]

    # Torso / shoulders
    draw.ellipse([115, 210, 285, 385], fill=coat)
    draw.ellipse([160, 235, 240, 360], fill=accent)

    # Ears
    if spec["ear"] == "pointed":
        draw.polygon([(125, 160), (140, 82), (182, 132)], fill=coat)
        draw.polygon([(136, 148), (146, 98), (172, 130)], fill=accent)
        draw.polygon([(275, 160), (260, 82), (218, 132)], fill=coat)
        draw.polygon([(264, 148), (254, 98), (228, 130)], fill=accent)
    else:
        draw.ellipse([96, 128, 152, 224], fill=accent)
        draw.ellipse([248, 128, 304, 224], fill=accent)

    # Head
    draw.ellipse([122, 110, 278, 256], fill=coat)
    # Muzzle
    draw.ellipse([166, 182, 234, 238], fill=accent)
    # Eyes
    draw.ellipse([156, 156, 178, 178], fill=(32, 32, 36))
    draw.ellipse([222, 156, 244, 178], fill=(32, 32, 36))
    draw.ellipse([161, 161, 168, 168], fill=(248, 248, 252))
    draw.ellipse([227, 161, 234, 168], fill=(248, 248, 252))
    # Nose
    if spec["species"] == "Cat":
        draw.polygon([(192, 194), (208, 194), (200, 206)], fill=(214, 118, 128))
    else:
        draw.ellipse([186, 188, 214, 208], fill=(38, 32, 32))
    # Collar + tag (synthetic studio marker)
    draw.arc([142, 230, 258, 272], start=15, end=165, fill=(24, 118, 108), width=10)
    draw.ellipse([190, 258, 210, 278], fill=(226, 178, 54))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


def ensure_demo_images_and_register() -> list[dict[str, Any]]:
    """Generate deterministic fictional portraits cleanly and update license provenance register."""
    DEMO_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    for spec in DEMO_PORTRAIT_SPECS:
        p = DEMO_IMAGES_DIR / spec["filename"]
        if not p.exists():
            _draw_pet_portrait(spec, p)
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        records.append(
            {
                "filename": spec["filename"],
                "species": spec["species"],
                "size_bytes": p.stat().st_size,
                "sha256": digest,
                "source": "Procedural Pillow SVG-style synthesis (Phase 1 local asset)",
                "license": "CC0-1.0 / MIT Original Project Asset (0 competition data)",
            }
        )

    lines = [
        "# Demonstration Asset Provenance & License Register",
        "",
        f"**Updated:** {utc_now_iso()}  ",
        "**Competition Isolation Rule:** Zero original PetFinder Adoption or Pawpularity competition JPEGs, descriptions, or identifiers are present in the PawDividend demonstration UI or public assets.",
        "",
        "| Asset Filename | Species | Size (Bytes) | Origin | License | SHA-256 Prefix |",
        "|---|---|---:|---|---|---|",
    ]
    for r in records:
        lines.append(
            f"| `{r['filename']}` | {r['species']} | {r['size_bytes']} | {r['source']} | {r['license']} | `{r['sha256'][:16]}` |"
        )
    lines.extend(
        [
            "",
            "> Two additional fictional animal profiles in the seed database omit portrait photos intentionally to demonstrate the conservative rules-based fallback (`predicted_visual_engagement = 30.0 +/- 20.5`).",
        ]
    )
    (RESEARCH_DIR / "demo-asset-license-register.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return records
