"""Generate the Phase 4 photorealistic fictional animal imagery with the OpenAI Images API.

All images are AI-generated fictional animals (no real pets). Requires OPENAI_API_KEY.
Existing outputs are skipped (use --force to regenerate). Prompts, model and SHA-256 of
every file are recorded in research/ai-imagery-prompts.json.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from PIL import Image

from pawdividend.config import PROJECT_ROOT, STATIC_DIR

MODEL = "gpt-image-2"
STYLE = ("Documentary-style studio portrait photograph of a fictional animal, calm dignified expression, "
         "looking at camera, soft directional light, shallow depth of field, crisp fur detail, "
         "seamless solid-colour backdrop, centred composition, no text, no watermark, no people, no collar tags.")
HERO_PROMPT = ("Editorial documentary photograph of a sleek black cat sitting on the right third of the frame, "
               "luminous emerald-green eyes, warm marigold rim light outlining the fur, deep ink-navy seamless backdrop, "
               "large dark negative space on the left, looking directly at camera, shallow depth of field, fine grain, "
               "hyperreal fur detail, no text, no watermark.")
ANIMALS = {
    "pet_01_bintang.png": "Gentle senior tan-brown Malaysian kampung mixed-breed dog with greying muzzle and soft eyes, warm cream backdrop.",
    "pet_02_mochi.png": "Playful cream tabby kitten with bright eyes, soft deep emerald backdrop.",
    "pet_03_kopi.png": "Calm tan medium-sized mixed-breed community dog, warm grey backdrop.",
    "pet_04_kuih.png": "Adult domestic shorthair tabby cat with amber eyes, warm marigold backdrop.",
    "pet_05_durian.png": "Older black-and-tan hound dog with soulful eyes, deep navy backdrop.",
    "pet_06_santan.png": "Small white domestic kitten with pale blue eyes, pale blue-grey backdrop.",
    "pet_07_ciku.png": "Young adult brown mixed-breed dog with one healed ear, neutral beige backdrop.",
    "pet_08_laksa.png": "Adult black domestic shorthair cat with round yellow-green eyes, deep marigold backdrop.",
    "pet_09_teko.png": "Senior cream-and-brown camp dog with grey muzzle, soft sage-green backdrop.",
    "pet_10_pandan.png": "Shy brown mackerel tabby cat looking slightly sideways, muted sage backdrop.",
    "pet_11_milo.png": "Small tan kampung puppy with floppy ears, warm cream backdrop.",
    "pet_12_kaya.png": "Adult ginger tabby cat with green eyes, deep navy backdrop.",
    "pet_13_serai.png": "Three-legged tricolour mixed terrier dog sitting steadily, soft grey backdrop.",
    "pet_14_halia.png": "Energetic young ginger cat with bright eyes, warm marigold backdrop.",
    "pet_15_rotiboy.png": "Shy dark chocolate-brown adult dog with gentle eyes, warm cream backdrop.",
    "pet_16_kelapa.png": "Adult blue-grey domestic shorthair cat with copper eyes, deep navy backdrop.",
}
MANIFEST = PROJECT_ROOT / "research" / "ai-imagery-prompts.json"


def generate(prompt: str, size: str) -> bytes:
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is required")
    body = json.dumps({"model": MODEL, "prompt": prompt, "size": size, "n": 1}).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations", data=body,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=240) as resp:
            payload = json.load(resp)
    except urllib.error.HTTPError as exc:  # pragma: no cover - network failure path
        raise RuntimeError(f"image generation failed: {exc.code} {exc.read().decode()[:300]}") from exc
    return base64.b64decode(payload["data"][0]["b64_json"])


def save_portrait(raw: bytes, target: Path) -> None:
    image = Image.open(BytesIO(raw)).convert("RGB")
    side = min(image.size)
    top = max(0, (image.size[1] - side) // 2)
    image = image.crop(((image.size[0] - side) // 2 if image.size[0] > side else 0, top,
                        (image.size[0] + side) // 2 if image.size[0] > side else side, top + side))
    image = image.resize((800, 600), Image.LANCZOS) if image.size[0] == image.size[1] else image.resize((800, 600), Image.LANCZOS)
    image.save(target, format="PNG", optimize=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    static = STATIC_DIR
    hero_path = static / "hero-cat.png"
    jobs: list[tuple[str, Path, str, str]] = []
    if args.force or not hero_path.exists() or hero_path.stat().st_size < 200_000:
        jobs.append(("hero", hero_path, HERO_PROMPT, "1536x1024"))
    for name, prompt in ANIMALS.items():
        target = static / "demo_images" / name
        if args.force or not target.exists() or target.stat().st_size < 120_000:
            jobs.append((name, target, f"{prompt} {STYLE}", "1024x1024"))
    print(f"generating {len(jobs)} image(s) with {MODEL}", flush=True)

    def run(job):
        name, target, prompt, size = job
        raw = generate(prompt, size)
        if name == "hero":
            Image.open(BytesIO(raw)).convert("RGB").save(target, format="PNG", optimize=True)
        else:
            save_portrait(raw, target)
        print("done", name, target.stat().st_size, flush=True)
        return name, prompt, target

    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in pool.map(run, jobs):
            pass

    entries = [{"file": "src/pawdividend/static/hero-cat.png", "role": "hero", "prompt": HERO_PROMPT,
                "sha256": hashlib.sha256(hero_path.read_bytes()).hexdigest()}]
    for name, prompt in ANIMALS.items():
        target = static / "demo_images" / name
        entries.append({"file": f"src/pawdividend/static/demo_images/{name}", "role": "profile portrait",
                        "prompt": f"{prompt} {STYLE}", "sha256": hashlib.sha256(target.read_bytes()).hexdigest()})
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps({
        "model": MODEL, "generated_at": datetime.now(timezone.utc).isoformat(),
        "note": "AI-generated fictional animals. No real pets are depicted. Used as demonstration imagery only.",
        "images": entries,
    }, indent=1))
    print("manifest ->", MANIFEST)


if __name__ == "__main__":
    main()
