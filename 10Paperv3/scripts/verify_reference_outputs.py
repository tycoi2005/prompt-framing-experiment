"""Compare regenerated analysis outputs with the R1 reference outputs.

``analysis/reference/`` holds the independently regenerated R1 reference CSVs
(corrected categorical AMEs, strict-extractor compliance audit and RQ4
sensitivity check). Run this after ``run_mixed_effects_analysis.py`` and
``run_compliance_sensitivity.py``; it exits non-zero if any shared numeric
column differs by more than ``TOLERANCE`` or if row sets differ.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "analysis"
REFERENCE = ANALYSIS / "reference"
TOLERANCE = 1e-5

KEYS = {
    "mixed_effects_pass.csv": ["stratum", "factor"],
    "mixed_effects_behavior.csv": ["stratum", "outcome", "factor"],
    "dominant_model_sensitivity.csv": ["stratum", "panel", "factor"],
    "compliance_ame_corrected.csv": ["stratum", "definition", "term"],
    "rq4_attenuation_recalculated.csv": ["definition", "spec", "term"],
}


def compare(name: str, keys: list[str]) -> bool:
    current = pd.read_csv(ANALYSIS / name)
    reference = pd.read_csv(REFERENCE / name)
    merged = current.merge(reference, on=keys, how="outer", suffixes=("", "_ref"), indicator=True)
    unmatched = int((merged["_merge"] != "both").sum())
    worst, worst_col = 0.0, ""
    for col in reference.columns:
        if col in keys or col not in current or not pd.api.types.is_float_dtype(reference[col]):
            continue
        diff = (merged[col] - merged[f"{col}_ref"]).abs().max()
        if diff > worst:
            worst, worst_col = float(diff), col
    ok = unmatched == 0 and len(current) == len(reference) and worst <= TOLERANCE
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {len(current)} rows, unmatched {unmatched}, "
          f"max abs diff {worst:.2e}{f' ({worst_col})' if worst_col else ''}")
    return ok


def main() -> int:
    results = [compare(name, keys) for name, keys in KEYS.items()]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
