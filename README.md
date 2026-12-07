# Prompt Framing Experiment - Replication Package

This repository contains the full replication package for the research paper: **"Prompt Framing Sensitivity in LLM-Based Coding Pipelines and Reasoning Tasks"** (Information and Software Technology submission INFSOF-D-26-01946).

## R1 revision: analysis update

The first revision changes only the analysis of the existing experimental data. No model generations were repeated and the experimental design is unchanged; all primary (14,400 runs) and follow-up data are kept as they were.

* **Corrected categorical AMEs** (`run_mixed_effects_analysis.py`): for the three-level tone and wrapper factors, each average marginal effect now sets the other non-reference indicator to zero in both the target and the reference design, so every AME is the contrast against neutral tone or plaintext input. The variational fit is initialized with a fixed seed (42). This regenerates `mixed_effects_pass.csv`, `mixed_effects_behavior.csv`, `dominant_model_sensitivity.csv`, `effect_size_summary.csv` and their audit files (manuscript Tables 13, 14, 15 and 17). The 8 supported Pass@1 contrasts and 16 supported compliance contrasts are unchanged.
* **Strict-extractor sensitivity audit for code-only compliance** (`run_compliance_sensitivity.py`): re-codes all 7,200 code responses with one common extractor. Local code compliance changes from 72.87% to 72.00% (59 responses reclassified, none of which passed), API Python stays at 93.39%, and the largest change in a compliance AME is 0.36 pp. The same script reruns the local-code RQ4 behavioral-adjustment check under both definitions (`rq4_attenuation_recalculated.csv`).
* **Figure 2(b)** (`figures/behavior_effects_compliance.png`) is redrawn from the corrected compliance AMEs by `plot_behavior_effects_compliance.py`. Figure 2(a) is unchanged.
* `10Paperv3/analysis/reference/` holds the independently regenerated R1 reference outputs; `verify_reference_outputs.py` checks the regenerated CSVs against them.

## Directory Structure

* `01PilotPhrase/`: Contains the pilot study phase, including prompt generation scripts (`generate_prompt_matrix.py`) and initial MBPP evaluations (`evaluate_mbpp.py`).
* `02ScalingPhrase/`: The core scaling experiments containing:
  * `apimodel/`: Scripts and prompt-matrix runners for evaluating hosted cloud API models (`gemini-flash`, `deepseek-v4-flash`).
  * `localmodel/`: Jupyter notebooks and evaluation runners for local Ollama models (`qwen2.5-7b`, `llama3.1-8b`, `gemma2-9b`, `deepseek-coder-6.7b`, `mistral-7b-instruct`, `nemotron-3-nano-4b`).
  * `results_analysis/`: Consolidated 14,400-run JSONL dataset (`prompt_framing_experiment_results.jsonl`), statistical scripts, audit reports, and analysis notebooks.
* `10Paperv3/`: The empirical manuscript source code (`LLM_Prompt_Framing_R00_updated.tex` in Elsevier CAS `cas-sc` format, plus earlier draft `report.tex`), reproducible statistical analysis pipeline (`scripts/`), generated CSV tables (`analysis/`), audit reports, and figures (`figures/`).
* `14ImprovePhrase/`: Major-revision empirical validation and audit package:
  * **Independent $k = 3$ repeated generations (14,398 / 14,400 valid runs across all 8 models):** `run_api_repeated.py`, `kaggle_repeated_runs_k3.ipynb`, `analyze_repeated_runs.py`, `results_api_repeated/`, `results_local_repeated/`.
  * **Unified validation suite (`run_revision_suite.py`, `kaggle_revision_suite.ipynb`, `analyze_revision_suite.py`, `results_revision/`):** 450 live end-to-end Python workflows with real error-feedback retries, 180 neutral paraphrase & length-matched controls, 20-task shared-regime comparison across 7 models, and the 15-task non-math SE coding benchmark (`se_benchmark_15.json`, 135 runs).
  * **Post-hoc audits:** `audit_compliance_metrics.py`, `audit_task_oracles.py`, `audit_replication_package.py`, and generated CSVs/reports in `analysis/`.

Earlier commits of this repository also contained the authors' thesis manuscript (`12Thesisv4/`). It is not part of the replication package and was removed in commit `4cb8e70`.

## Prerequisites

To fully replicate the experiments, you may need:
1. **Python 3.11** (the R1 results were regenerated with Python 3.11.10). Install the analysis dependencies, pinned to the versions used, with `pip install -r requirements.txt`.
2. **Ollama**: Required for running the local model experiments (`v0.20.0` used in the paper). Ensure the Ollama service is running (`ollama serve`) before executing those notebooks.
3. **API Keys**: To run the API models in `02ScalingPhrase/apimodel/`, you must provide your own API keys via `.env` files (these have been intentionally excluded from this repository).
4. **LaTeX**: A standard TeX distribution (e.g., TeX Live, MiKTeX) is needed to compile the manuscript in `10Paperv3/`.

## Compiling the Manuscript (`10Paperv3`)

```bash
cd 10Paperv3
pdflatex -interaction=nonstopmode -halt-on-error LLM_Prompt_Framing_R00_updated.tex
bibtex LLM_Prompt_Framing_R00_updated
pdflatex -interaction=nonstopmode -halt-on-error LLM_Prompt_Framing_R00_updated.tex
pdflatex -interaction=nonstopmode -halt-on-error LLM_Prompt_Framing_R00_updated.tex
```

## Running the Reproducible Statistical Pipeline

The `02ScalingPhrase/results_analysis/` and `10Paperv3/scripts/` directories contain the pre-aggregated 14,400-run JSONL dataset and the Python scripts used to generate every number in the paper: descriptive tables, mixed-effects logistic/linear models, clustered LPM robustness checks, Benjamini–Hochberg FDR adjustments, post-treatment behavioral adjustments, dominant-model leave-one-out sensitivity, two-way interaction tests, formal model-vs-prompt variance decomposition, effect-size reporting, task characterization, design-based power/MDE analysis, single-run noise floors, and the end-to-end parser/retry replay. Run from `10Paperv3/scripts`:

```bash
cd 10Paperv3/scripts
python3 recompute_manuscript_tables.py           # descriptive tables, behavior, mediation
python3 run_clustered_lpm_analysis.py            # clustered-LPM robustness check
python3 apply_multiple_comparison_correction.py   # Benjamini-Hochberg audit
python3 run_mixed_effects_analysis.py            # main inferential models + dominant-model
                                                 # sensitivity + Nemotron task summary
python3 run_compliance_sensitivity.py            # strict-extractor compliance audit +
                                                 # local-code RQ4 sensitivity check
python3 run_interaction_analysis.py              # two-way prompt-factor interactions +
                                                 # factor-by-model omnibus Wald tests
python3 characterize_task_datasets.py            # quantitative characterization of the
                                                 # four 50-task evaluation benchmarks
python3 run_variance_decomposition.py            # formal model-vs-prompt comparison
python3 run_effect_size_summary.py               # consolidated effect-size ledger
python3 run_api_behavior_adjustment.py           # RQ4 behavioral adjustment for the API strata
python3 run_power_analysis.py                    # design-based power analysis (MDE at 80/90%)
python3 run_single_run_noise.py                  # single-run Bernoulli noise floor vs clustered SE
python3 run_pipeline_replay.py                   # offline end-to-end replay: strict parser +
                                                 # reformat-retry policy
python3 make_figures.py                          # manuscript figures, including the labelled,
                                                 # 95%-CI behavior panels; Figure 2(b) via
                                                 # plot_behavior_effects_compliance.py
python3 verify_reference_outputs.py              # compare with analysis/reference/ (R1)
```

`run_mixed_effects_analysis.py` and `run_compliance_sensitivity.py` take several minutes each (posterior Monte Carlo draws). `make_figures.py` needs `analysis/compliance_ame_corrected.csv`, so run `run_compliance_sensitivity.py` first.

The `02ScalingPhrase/results_analysis/scripts/` directory mirrors the same scripts for readers who start from the raw experiment tree. The mirrored mixed-effects, compliance and effect-size scripts write to `02ScalingPhrase/results_analysis/analysis/` and `audits/`.

## License & Data Availability

All prompt templates, evaluation scripts, analysis notebooks, and aggregated result datasets are publicly available.
