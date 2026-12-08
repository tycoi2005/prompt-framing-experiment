# Local mathematics calibration (12 May 2026)

Seven Ollama-cloud models (gemma3:4b, gemma3:12b, gemma4:31b, gpt-oss:120b, ministral-3:8b, nemotron-3-nano:30b, rnj-1:8b) answered the VietJack candidate tasks once each with `../run_vietjack_math_ollama_cloud.py`. They are not the six models of the main experiment.

- `results_vietjack_math_cloud/`: raw runs on the v2 task set (71 tasks).
- `results_vietjack_math_cloud_v3/`, `_v4/`, `_v5/`: the same responses re-evaluated after each task-set revision (`../problems/VietJack_OnVao10_2026.math.v3–v5.json` and their `.audit.csv` files). Each `summary.json` records the change and `transform_audit.csv` lists every row kept or removed.

The v5 set (50 tasks) was built from the 65-task v4 set: 14 of the 19 tasks no model solved and one task with an exact-radical answer were removed; the other five zero-solved tasks were kept to make up 50. Difficulty is the number of calibration models that solved the task (hard 0–1, medium 2–3, easy 4–6), recorded as `solved_model_count` in `../problems/VietJack_OnVao10_2026.math.v5.json`.
