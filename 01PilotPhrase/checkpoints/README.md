# Local Python pilot and task selection (16 April 2026)

`checkpints20260416_vnmath192/` holds the pilot that selected the 50 local Python tasks and assigned their difficulty tiers.

- `VNSchoolMathProblems.v0.3.json`: the 192 candidate TOANMATH tasks.
- `checkpoint_<model>.jsonl`: one single-prompt run per task, produced by `01PilotPhrase/evaluate_mbpp.py`. The three models used for selection are gemma2:9b, llama3.1:8b and qwen2.5:7b. The two `prism-ml-Ternary-Bonsai` runs were tried and not used.
- `firstrunanalysis2.ipynb`: the selection notebook. `FirstRunAnalysis.ipynb` is an earlier exploratory version.
- `VNSchoolMathProblems_lite.v0.4.json` to `v0.7.json`: the selected tasks at each step. `v0.7` is the final 50-task set used in the experiment (`old_id` gives the candidate task ID).

## Selection procedure (as executed in `firstrunanalysis2.ipynb`)

A model solves a task when it passes all 7 tests.

| Group (192 tasks) | Tasks | Kept |
|---|---:|---|
| Solved by all three models | 4 | no |
| Solved by two models | 9 | yes (easy) |
| Solved by one model | 15 | yes (medium) |
| Solved by none, 1–6 of the 21 tests passed in total | 24 | yes (hard) |
| Solved by none, 7–12 tests passed in total (tasks 17, 101, 144, 173) | 4 | no (outside the notebook's 0–6 binning) |
| Solved by none, no test passed | 136 | no; candidate tasks 1 and 2 added back to reach 50 (hard) |

This gives 50 tasks: 9 easy, 15 medium and 26 hard.
