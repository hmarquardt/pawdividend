"""Train open-license Austin adoption fallback model for PawDividend Phase 1."""

from __future__ import annotations

import json

from pawdividend.open_models import train_and_export_open_austin_model

if __name__ == "__main__":
    summary = train_and_export_open_austin_model()
    print(json.dumps(summary, indent=2))
