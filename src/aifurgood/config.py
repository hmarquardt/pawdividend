"""Central configuration and deterministic seed utilities for AI Fur Good."""

from __future__ import annotations

import hashlib
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
DATA_DIR: Path = PROJECT_ROOT / "data"
ADOPTION_DIR: Path = DATA_DIR / "petfinder-adoption-prediction"
PAWPULARITY_DIR: Path = DATA_DIR / "petfinder-pawpularity-score"
EXTERNAL_DATA_DIR: Path = DATA_DIR / "external"
DOC_DIR: Path = PROJECT_ROOT / "doc"
RESEARCH_DIR: Path = PROJECT_ROOT / "research"
ARTIFACTS_DIR: Path = PROJECT_ROOT / "artifacts"
ARTIFACTS_PUBLIC_DIR: Path = ARTIFACTS_DIR / "public"
ARTIFACTS_FIGURES_DIR: Path = ARTIFACTS_PUBLIC_DIR / "figures"
ARTIFACTS_PRIVATE_DIR: Path = ARTIFACTS_DIR / "private"
REPORTS_DIR: Path = PROJECT_ROOT / "reports"
NOTEBOOKS_DIR: Path = PROJECT_ROOT / "notebooks"

GLOBAL_SEED: int = 42


def derive_seed(experiment_id: str, base_seed: int = GLOBAL_SEED) -> int:
    """Derive a deterministic 32-bit unsigned integer seed from an experiment identifier."""
    payload = f"{base_seed}:{experiment_id}".encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    return int.from_bytes(digest[:4], byteorder="big", signed=False)
