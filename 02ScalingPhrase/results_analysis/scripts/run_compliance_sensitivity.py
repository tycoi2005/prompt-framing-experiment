"""Strict-extractor sensitivity audit for code-only compliance (R1 revision).

The primary code-only compliance indicator uses the runner's stored
``extracted_code`` (falling back to ``strict_extract_code`` where a runner did
not store it). This audit re-codes every code response with one common
extractor, ``strict_extract_code(response_text)``, and checks how much the
compliance results depend on the extraction procedure.

Outputs (in ``10Paperv3/analysis/``):

``compliance_strict_rates.csv``
    Compliance counts and rates per stratum under the original and the strict
    definition, the number of reclassified responses, and how many of those
    passed the functional tests.
``compliance_ame_corrected.csv``
    Mixed-effects compliance AMEs (same model as ``run_mixed_effects_analysis``:
    model fixed effects, base-task random intercept, fit seed 42, 4,000
    posterior draws per term, mutually exclusive tone/format levels) for every
    stratum under the original definition and, where the two definitions
    differ, under the strict definition. ``corrected_*`` columns are the
    reported estimates. ``old_*`` columns reproduce the superseded coding in
    which the other tone/format indicator was left at its observed value; they
    are kept only so the size of the correction can be audited and must not be
    reported.
``rq4_attenuation_recalculated.csv``
    Local-code RQ4 behavioral-adjustment check under both definitions: OLS of
    Pass@1 on the prompt factors with model and base-task fixed effects,
    without controls (total), controlling for compliance, and controlling for
    compliance, log tokens and log duration (all3).
``compliance_sensitivity_audit.md`` (in ``10Paperv3/``, or ``audits/`` in the mirror)
    Human-readable summary of the three tables.
"""
from __future__ import annotations

import math
import warnings

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.special import expit
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

from recompute_manuscript_tables import (
    AUDIT_DIR,
    OUT_DIR,
    PROMPT_TERMS,
    TERM_LABELS,
    load_dataset,
    strict_extract_code,
)
from run_mixed_effects_analysis import BASE_SEED, N_DRAWS, SIBLING_TERMS

OUT_RATES = OUT_DIR / "compliance_strict_rates.csv"
OUT_AME = OUT_DIR / "compliance_ame_corrected.csv"
OUT_RQ4 = OUT_DIR / "rq4_attenuation_recalculated.csv"
OUT_AUDIT = AUDIT_DIR / "compliance_sensitivity_audit.md"

RHS = " + ".join(PROMPT_TERMS) + " + C(modelname)"
CHUNK = 100
RQ4_SPECS = {
    "total": "",
    "compliance": " + {out}",
    "all3": " + {out} + log_completion_tokens + log_duration",
}


def code_compliant(response: str, code: str) -> int:
    """Code-only compliance: non-empty code and < 15% non-code characters."""
    return int(bool(response) and bool(code) and max(0, len(response) - len(code)) / len(response) < 0.15)


def add_definitions(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["stratum"] = df["modeltype"] + " " + df["task_type"]
    df["passed"] = df["passed"].astype(int)
    df["original"] = df["result_only"].astype(int)
    strict_code = df["response_text"].map(lambda t: code_compliant(t, strict_extract_code(t)))
    strict_math = ((df["response_chars"] > 0) & (df["response_chars"] < 50)).astype(int)
    df["strict"] = np.where(df["task_type"].eq("code"), strict_code, strict_math)
    return df


def compliance_rates(df: pd.DataFrame) -> list[dict[str, object]]:
    rows = []
    for stratum, g in df.groupby("stratum"):
        changed = g["original"] != g["strict"]
        rows.append(
            {
                "stratum": stratum,
                "runs": len(g),
                "original_compliant": int(g["original"].sum()),
                "original_rate_pct": 100 * g["original"].mean(),
                "strict_compliant": int(g["strict"].sum()),
                "strict_rate_pct": 100 * g["strict"].mean(),
                "reclassified": int(changed.sum()),
                "reclassified_passed": int(g.loc[changed, "passed"].sum()),
            }
        )
    return rows


def compliance_ames(g: pd.DataFrame, stratum: str, outcome: str) -> list[dict[str, object]]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = BinomialBayesMixedGLM.from_formula(
            f"{outcome} ~ {RHS}", {"base_task": "0 + C(base_task)"}, g
        )
        np.random.seed(BASE_SEED)
        fit = model.fit_vb()
    converged = bool(fit.optim_retvals["success"])
    x = np.asarray(model.exog, dtype=float)
    mu = np.asarray(fit.fe_mean, dtype=float)
    sd = np.asarray(fit.fe_sd, dtype=float)
    re_sd = float(np.exp(fit.vcp_mean[0]))

    rows = []
    for i, term in enumerate(PROMPT_TERMS):
        j = model.exog_names.index(term)
        rng = np.random.default_rng(BASE_SEED + i)
        draws = rng.multivariate_normal(mu, np.diag(sd**2), size=N_DRAWS)
        x1, x0 = x.copy(), x.copy()
        x1[:, j], x0[:, j] = 1.0, 0.0
        a1, a0 = x1.copy(), x0.copy()
        if term in SIBLING_TERMS:
            q = model.exog_names.index(SIBLING_TERMS[term])
            a1[:, q] = 0.0
            a0[:, q] = 0.0
        old, new = [], []
        for k in range(0, N_DRAWS, CHUNK):
            u = rng.normal(0.0, re_sd, size=(CHUNK, len(x)))
            d = draws[k : k + CHUNK]
            old.extend((expit(d @ x1.T + u) - expit(d @ x0.T + u)).mean(axis=1) * 100)
            new.extend((expit(d @ a1.T + u) - expit(d @ a0.T + u)).mean(axis=1) * 100)
        rows.append(
            {
                "stratum": stratum,
                "definition": outcome,
                "term": term,
                "beta": mu[j],
                "sd": sd[j],
                "old_ame": np.mean(old),
                "old_lo": np.percentile(old, 2.5),
                "old_hi": np.percentile(old, 97.5),
                "corrected_ame": np.mean(new),
                "corrected_lo": np.percentile(new, 2.5),
                "corrected_hi": np.percentile(new, 97.5),
                "difference": np.mean(new) - np.mean(old),
                "p": math.erfc(abs(mu[j] / sd[j]) / math.sqrt(2)),
                "converged": converged,
            }
        )
    return rows


def rq4_attenuation(g: pd.DataFrame) -> list[dict[str, object]]:
    rows = []
    for outcome in ("original", "strict"):
        for spec, controls in RQ4_SPECS.items():
            fit = smf.ols(
                f"passed ~ {RHS} + C(base_task){controls.format(out=outcome)}", g
            ).fit()
            for term in PROMPT_TERMS:
                rows.append(
                    {
                        "definition": outcome,
                        "spec": spec,
                        "term": term,
                        "pp": fit.params[term] * 100,
                        "p": fit.pvalues[term],
                    }
                )
    return rows


def write_audit(rates: pd.DataFrame, ames: pd.DataFrame, rq4: pd.DataFrame) -> None:
    lines = [
        "# Code-only compliance: strict-extractor sensitivity audit",
        "",
        "Generated by `scripts/run_compliance_sensitivity.py` from the 14,400 primary runs.",
        "Strict definition: `strict_extract_code(response_text)` applied to every code",
        "response (first fenced block, or an unfenced response starting with",
        "`def`/`import`/`from`); math keeps the < 50-character rule, excluding empty responses.",
        "",
        "## Compliance rates",
        "",
        "| Stratum | Runs | Original % | Strict % | Reclassified | Reclassified & passed |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in rates.itertuples():
        lines.append(
            f"| {r.stratum} | {r.runs} | {r.original_rate_pct:.2f} | {r.strict_rate_pct:.2f} "
            f"| {r.reclassified} | {r.reclassified_passed} |"
        )

    lines += [
        "",
        "## Mixed-effects compliance AMEs (corrected categorical contrasts)",
        "",
        "| Stratum | Definition | Contrast | AME pp [95% interval] | p |",
        "|---|---|---|---:|---:|",
    ]
    for r in ames.itertuples():
        lines.append(
            f"| {r.stratum} | {r.definition} | {TERM_LABELS[r.term]} | "
            f"{r.corrected_ame:+.2f} [{r.corrected_lo:+.2f}, {r.corrected_hi:+.2f}] | {r.p:.3g} |"
        )
    local = ames[ames["stratum"].eq("local code")].pivot(index="term", columns="definition", values="corrected_ame")
    if "strict" in local:
        delta = (local["strict"] - local["original"]).abs()
        lines += [
            "",
            f"Maximum absolute AME change, local code, original vs strict: {delta.max():.2f} pp "
            f"({TERM_LABELS[delta.idxmax()]}).",
        ]

    lines += [
        "",
        "## RQ4 behavioral adjustment, local code (OLS with model and task fixed effects)",
        "",
        "| Contrast | Spec | Original pp (p) | Strict pp (p) | Abs. change pp |",
        "|---|---|---:|---:|---:|",
    ]
    wide = rq4.pivot_table(index=["spec", "term"], columns="definition", values=["pp", "p"])
    for spec in RQ4_SPECS:
        for term in PROMPT_TERMS:
            o, s = wide.loc[(spec, term), ("pp", "original")], wide.loc[(spec, term), ("pp", "strict")]
            po, ps = wide.loc[(spec, term), ("p", "original")], wide.loc[(spec, term), ("p", "strict")]
            lines.append(
                f"| {TERM_LABELS[term]} | {spec} | {o:+.2f} ({po:.3f}) | {s:+.2f} ({ps:.3f}) | {abs(s - o):.2f} |"
            )
    for spec in ("compliance", "all3"):
        sub = wide.loc[spec]
        change = (sub[("pp", "strict")] - sub[("pp", "original")]).abs().max()
        lines.append(f"\nMaximum absolute change with `{spec}` controls: {change:.2f} pp.")
    OUT_AUDIT.write_text("\n".join(lines) + "\n")


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    df = add_definitions(load_dataset())
    assert len(df) == 14400
    assert ((df["tone_aggressive"] + df["tone_polite"]) <= 1).all()
    assert ((df["format_json"] + df["format_xml"]) <= 1).all()

    rates = pd.DataFrame(compliance_rates(df))
    rates.to_csv(OUT_RATES, index=False)
    print(rates.to_string(index=False), flush=True)

    ame_rows = []
    for stratum, g in df.groupby("stratum"):
        outcomes = ["original", "strict"] if (g["original"] != g["strict"]).any() else ["original"]
        for outcome in outcomes:
            ame_rows.extend(compliance_ames(g, stratum, outcome))
            print("fitted", stratum, outcome, flush=True)
    ames = pd.DataFrame(ame_rows)
    ames.to_csv(OUT_AME, index=False)

    rq4 = pd.DataFrame(rq4_attenuation(df[df["stratum"].eq("local code")]))
    rq4.to_csv(OUT_RQ4, index=False)

    write_audit(rates, ames, rq4)
    print("wrote", OUT_AME.name, OUT_RQ4.name, OUT_RATES.name, OUT_AUDIT.name)


if __name__ == "__main__":
    main()
