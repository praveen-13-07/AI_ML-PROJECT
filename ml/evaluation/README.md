# Model Evaluation & Fairness (`ml/evaluation/`)

This module evaluates all trained Phase 3 checkpoints on the held-out `test.csv`
split and checks fairness across skin-tone subgroups.

## Files
- `metrics.py`: Computes Precision, Recall, F1, ROC-AUC, PR-AUC, confusion matrices, validation-only threshold tuning, and Monk/Fitzpatrick subgroup metrics.
- `plots.py`: Generates loss curves, model comparison charts, per-class PR/ROC-AUC heatmaps, confusion matrices, and skin-tone subgroup charts under `ml/evaluation/figures/`.
- `evaluate_models.py`: Loads checkpoints, selects the best model strictly on `val.csv`, evaluates all models on `test.csv`, and writes `evaluation_report.json` + `ml/saved_models/best_model_config.json`.
