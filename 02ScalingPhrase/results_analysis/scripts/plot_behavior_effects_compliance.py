"""Figure 2(b): prompt-factor effects on result-only compliance (local strata).

Plots the corrected categorical compliance AMEs and their 95% posterior
intervals for local code and local math under the original compliance
definition, read from ``analysis/compliance_ame_corrected.csv`` (written by
``run_compliance_sensitivity.py``).

Usage: python3 plot_behavior_effects_compliance.py [path/to/compliance_ame_corrected.csv]
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FormatStrFormatter

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "analysis" / "compliance_ame_corrected.csv"
OUTPUT = ROOT / "figures" / "behavior_effects_compliance.png"

TERMS = ["tone_aggressive", "tone_polite", "role_vs_no_role", "format_json", "format_xml"]
LABELS = ["Aggressive tone", "Polite tone", "Role framing", "JSON wrapper", "XML wrapper"]
STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 12,
    "axes.unicode_minus": True,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
}


def save_behavior_effects_compliance(source: Path = DEFAULT_SOURCE) -> Path:
    d = pd.read_csv(source)
    OUTPUT.parent.mkdir(exist_ok=True)
    with plt.rc_context(STYLE):
        fig, axs = plt.subplots(2, 1, figsize=(10.57, 5.52), sharex=True)
        fig.subplots_adjust(left=0.197, right=0.865, top=0.925, bottom=0.14, hspace=0.30)
        for ax, stratum in zip(axs, ["local code", "local math"]):
            g = d[(d["stratum"] == stratum) & (d["definition"] == "original")].set_index("term").loc[TERMS]
            assert len(g) == 5 and g["converged"].all()
            v = g["corrected_ame"].to_numpy()
            lo = g["corrected_lo"].to_numpy()
            hi = g["corrected_hi"].to_numpy()
            assert np.all(lo <= v) and np.all(v <= hi)
            y = np.arange(5)
            ax.barh(y, v, height=0.64, color="#8863a4", zorder=2)
            ax.errorbar(v, y, xerr=[v - lo, hi - v], fmt="none", ecolor="#414141",
                        elinewidth=1.15, capsize=3, capthick=1.15, zorder=3)
            for i, val in enumerate(v):
                x = lo[i] - 0.42 if val < 0 else hi[i] + 0.42
                ax.text(x, i, f"{val:+.2f}".replace("-", "−"), ha="right" if val < 0 else "left",
                        va="center", fontsize=10, color="#222222")
            ax.set_yticks(y, LABELS)
            ax.invert_yaxis()
            ax.set_ylim(4.55, -0.55)
            ax.set_title(stratum.capitalize(), loc="left", fontweight="bold", fontsize=15, pad=7)
            ax.set_xlim(-10.5, 10.5)
            ax.set_xticks(np.arange(-10, 10.1, 2.5))
            ax.xaxis.set_major_formatter(FormatStrFormatter("%.1f"))
            ax.grid(axis="x", linestyle=":", color="#dedede", linewidth=1, zorder=0)
            ax.axvline(0, color="#202020", linewidth=1.2, zorder=4)
            ax.tick_params(axis="y", length=0, pad=5)
            ax.tick_params(axis="x", length=5, width=1)
            for spine in ["top", "right", "left"]:
                ax.spines[spine].set_visible(False)
            ax.spines["bottom"].set_linewidth(1.1)
        axs[-1].set_xlabel("Effect on result-only compliance, percentage points", labelpad=7)
        fig.savefig(OUTPUT, dpi=300)
        plt.close(fig)
    return OUTPUT


if __name__ == "__main__":
    print(save_behavior_effects_compliance(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SOURCE))
