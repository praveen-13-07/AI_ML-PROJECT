"""Evaluation metrics, threshold calibration, and skin-tone subgroup fairness.

All threshold tuning and best-model selection happen strictly on `val.csv`.
The held-out `test.csv` split is evaluated once per model for unbiased reporting.
"""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def find_val_optimal_thresholds(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    target_names: list[str],
) -> dict[str, float]:
    """Select per-class F1-maximizing thresholds strictly on validation data."""
    candidates = np.round(np.arange(0.20, 0.81, 0.05), 2)
    best_thresholds: dict[str, float] = {}
    for idx, name in enumerate(target_names):
        col_y = y_true[:, idx]
        col_p = y_prob[:, idx]
        best_thr = 0.50
        best_f1 = -1.0
        for thr in candidates:
            preds = (col_p >= thr).astype(int)
            score = float(f1_score(col_y, preds, zero_division=0))
            if score > best_f1:
                best_f1 = score
                best_thr = float(thr)
        best_thresholds[name] = round(best_thr, 2)
    return best_thresholds


def compute_multilabel_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    target_names: list[str],
    thresholds: dict[str, float] | float = 0.5,
) -> dict[str, Any]:
    """Compute per-class and macro Precision, Recall, F1, ROC-AUC, PR-AUC, and CMs."""
    per_class: dict[str, dict[str, Any]] = {}
    precisions: list[float] = []
    recalls: list[float] = []
    f1s: list[float] = []
    roc_aucs: list[float] = []
    pr_aucs: list[float] = []

    for idx, name in enumerate(target_names):
        col_y = y_true[:, idx].astype(int)
        col_p = y_prob[:, idx]
        thr = thresholds[name] if isinstance(thresholds, dict) else float(thresholds)
        col_pred = (col_p >= thr).astype(int)

        prec = float(precision_score(col_y, col_pred, zero_division=0))
        rec = float(recall_score(col_y, col_pred, zero_division=0))
        f1 = float(f1_score(col_y, col_pred, zero_division=0))

        tn, fp, fn, tp = confusion_matrix(col_y, col_pred, labels=[0, 1]).ravel()
        pos_count = int(col_y.sum())
        neg_count = int(len(col_y) - pos_count)

        roc_auc: float | None = None
        pr_auc: float | None = None
        if len(np.unique(col_y)) > 1:
            roc_auc = round(float(roc_auc_score(col_y, col_p)), 4)
            pr_auc = round(float(average_precision_score(col_y, col_p)), 4)
            roc_aucs.append(roc_auc)
            pr_aucs.append(pr_auc)

        precisions.append(prec)
        recalls.append(rec)
        f1s.append(f1)

        per_class[name] = {
            "threshold": thr,
            "support_positive": pos_count,
            "support_negative": neg_count,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "roc_auc": roc_auc,
            "pr_auc": pr_auc,
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        }

    return {
        "macro": {
            "precision": round(float(np.mean(precisions)), 4),
            "recall": round(float(np.mean(recalls)), 4),
            "f1": round(float(np.mean(f1s)), 4),
            "roc_auc": round(float(np.mean(roc_aucs)), 4) if roc_aucs else None,
            "pr_auc": round(float(np.mean(pr_aucs)), 4) if pr_aucs else None,
        },
        "per_class": per_class,
    }


def assign_monk_band(val: Any) -> str:
    """Group Monk Skin Tone (1-10) into standard sample-sufficient fairness bands."""
    if pd.isna(val):
        return "Missing"
    mst = int(float(val))
    if mst <= 2:
        return "Light (MST 1-2)"
    if mst <= 4:
        return "Medium (MST 3-4)"
    return "Darker (MST 5-8)"


def assign_fitzpatrick_band(val: Any) -> str:
    """Group Fitzpatrick Skin Type into Light, Medium, Dark, or Unspecified."""
    if pd.isna(val) or str(val) == "NONE_IDENTIFIED":
        return "Unspecified"
    s = str(val).strip()
    if s in {"FST1", "FST2"}:
        return "Light (FST 1-2)"
    if s in {"FST3", "FST4"}:
        return "Medium (FST 3-4)"
    if s in {"FST5", "FST6"}:
        return "Dark (FST 5-6)"
    return "Unspecified"


def compute_subgroup_metrics(
    meta_df: pd.DataFrame,
    y_true: np.ndarray,
    y_prob: np.ndarray,
    target_names: list[str],
    group_col_fn,
    source_col: str,
    min_samples: int = 15,
) -> dict[str, Any]:
    """Evaluate macro and per-class metrics across skin-tone subgroups."""
    bands = meta_df[source_col].apply(group_col_fn)
    results: dict[str, Any] = {}

    for band_name in sorted(bands.unique()):
        mask = (bands == band_name).to_numpy()
        n_samples = int(mask.sum())
        if n_samples < min_samples:
            results[band_name] = {
                "n_samples": n_samples,
                "status": f"skipped (n < {min_samples})",
            }
            continue

        metrics = compute_multilabel_metrics(
            y_true[mask], y_prob[mask], target_names=target_names, thresholds=0.5
        )
        results[band_name] = {
            "n_samples": n_samples,
            "status": "evaluated",
            "macro": metrics["macro"],
            "per_class": metrics["per_class"],
        }
    return results
