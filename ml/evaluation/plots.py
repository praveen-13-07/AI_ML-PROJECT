"""Visualization generators for Phase 3 model comparison and error analysis."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns


sns.set_theme(style="whitegrid", context="notebook")


def plot_training_curves(histories: dict[str, dict[str, Any]], output_path: Path) -> Path:
    """Plot train vs validation loss and validation ROC-AUC across epochs for all models."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    n_models = len(histories)
    fig, axes = plt.subplots(2, n_models, figsize=(5.5 * n_models, 8), squeeze=False)

    for col_idx, (name, hist_obj) in enumerate(histories.items()):
        rows = hist_obj["history"]
        epochs = [r["epoch"] for r in rows]
        train_loss = [r["train_loss"] for r in rows]
        val_loss = [r["val_loss"] for r in rows]
        val_roc = [r["val_macro_roc_auc"] for r in rows]
        best_ep = hist_obj["best_epoch"]

        ax_loss = axes[0, col_idx]
        ax_loss.plot(epochs, train_loss, label="Train Loss", marker="o", markersize=3)
        ax_loss.plot(epochs, val_loss, label="Val Loss", marker="s", markersize=3)
        ax_loss.axvline(best_ep, color="green", linestyle="--", alpha=0.7, label=f"Best Ep ({best_ep})")
        ax_loss.set_title(f"{name} — Loss Curves")
        ax_loss.set_xlabel("Epoch")
        ax_loss.set_ylabel("BCEWithLogitsLoss")
        ax_loss.legend(fontsize=8)

        ax_roc = axes[1, col_idx]
        ax_roc.plot(epochs, val_roc, color="#5C8D73", marker="o", markersize=3, label="Val Macro ROC-AUC")
        ax_roc.axvline(best_ep, color="green", linestyle="--", alpha=0.7)
        ax_roc.set_title(f"{name} — Val Macro ROC-AUC")
        ax_roc.set_xlabel("Epoch")
        ax_roc.set_ylabel("ROC-AUC")
        ax_roc.set_ylim(0.45, 0.90)
        ax_roc.legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path


def plot_model_comparison(test_reports: dict[str, dict[str, Any]], output_path: Path) -> Path:
    """Plot macro Test Precision, Recall, F1, ROC-AUC, and PR-AUC across models."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    metric_keys = ["precision", "recall", "f1", "roc_auc", "pr_auc"]
    metric_labels = ["Precision", "Recall", "F1-Score", "ROC-AUC", "PR-AUC"]
    model_names = list(test_reports.keys())

    x = np.arange(len(metric_keys))
    width = 0.25
    fig, ax = plt.subplots(figsize=(10, 5))
    palette = ["#B8A9C9", "#6B9080", "#3A6B7C"]

    for idx, model_name in enumerate(model_names):
        macro = test_reports[model_name]["test_at_0_5"]["macro"]
        vals = [macro[k] or 0.0 for k in metric_keys]
        bars = ax.bar(x + (idx - 1) * width, vals, width, label=model_name, color=palette[idx % len(palette)])
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=8)

    ax.set_xticks(x)
    ax.set_xticklabels(metric_labels)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Score")
    ax.set_title("Held-Out Test Set Model Comparison (Macro Averages @ Threshold 0.50)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path


def plot_per_class_pr_auc(test_reports: dict[str, dict[str, Any]], target_names: list[str], output_path: Path) -> Path:
    """Plot per-class Test PR-AUC and ROC-AUC heatmap/bars across models."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    model_names = list(test_reports.keys())
    pr_matrix = np.zeros((len(model_names), len(target_names)))
    roc_matrix = np.zeros((len(model_names), len(target_names)))

    for i, m_name in enumerate(model_names):
        pc = test_reports[m_name]["test_at_0_5"]["per_class"]
        for j, t_name in enumerate(target_names):
            pr_matrix[i, j] = pc[t_name]["pr_auc"] or 0.0
            roc_matrix[i, j] = pc[t_name]["roc_auc"] or 0.0

    short_names = [t.replace("textures_", "").replace("symptom_", "") for t in target_names]
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))

    sns.heatmap(pr_matrix, annot=True, fmt=".3f", cmap="YlGn", xticklabels=short_names, yticklabels=model_names, vmin=0.0, vmax=1.0, ax=axes[0])
    axes[0].set_title("Held-Out Test PR-AUC per Attribute")

    sns.heatmap(roc_matrix, annot=True, fmt=".3f", cmap="PuBu", xticklabels=short_names, yticklabels=model_names, vmin=0.4, vmax=0.9, ax=axes[1])
    axes[1].set_title("Held-Out Test ROC-AUC per Attribute")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path


def plot_confusion_matrices_for_model(
    model_name: str,
    per_class_metrics: dict[str, dict[str, Any]],
    target_names: list[str],
    output_path: Path,
) -> Path:
    """Plot a 1x5 row of 2x2 confusion matrices for one model on the test set."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, len(target_names), figsize=(3.4 * len(target_names), 3.3))

    for ax, t_name in zip(axes, target_names):
        cm = per_class_metrics[t_name]["confusion_matrix"]
        mat = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
        sns.heatmap(
            mat,
            annot=True,
            fmt="d",
            cmap="Blues",
            cbar=False,
            xticklabels=["Pred 0", "Pred 1"],
            yticklabels=["True 0", "True 1"],
            ax=ax,
        )
        short = t_name.replace("textures_", "").replace("symptom_", "")
        ax.set_title(f"{short}\nF1={per_class_metrics[t_name]['f1']:.2f}", fontsize=9)

    plt.suptitle(f"{model_name} — Test Set Confusion Matrices (Threshold 0.50)", fontsize=12, y=1.04)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path


def plot_skin_tone_fairness(
    best_model_name: str,
    monk_subgroups: dict[str, Any],
    output_path: Path,
) -> Path:
    """Plot macro ROC-AUC, PR-AUC, and F1 across Monk Skin Tone bands."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    bands = [b for b, info in monk_subgroups.items() if info.get("status") == "evaluated"]
    metrics = ["f1", "roc_auc", "pr_auc"]
    labels = ["Macro F1", "Macro ROC-AUC", "Macro PR-AUC"]

    x = np.arange(len(bands))
    width = 0.25
    fig, ax = plt.subplots(figsize=(9, 4.5))
    colors = ["#8475A5", "#4D7C6F", "#C49A6C"]

    for idx, (m_key, m_lbl) in enumerate(zip(metrics, labels)):
        vals = [monk_subgroups[b]["macro"][m_key] or 0.0 for b in bands]
        bars = ax.bar(x + (idx - 1) * width, vals, width, label=m_lbl, color=colors[idx])
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width() / 2, h),
                        ha="center", va="bottom", fontsize=8)

    tick_labels = [f"{b}\n(n={monk_subgroups[b]['n_samples']})" for b in bands]
    ax.set_xticks(x)
    ax.set_xticklabels(tick_labels)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Score")
    ax.set_title(f"{best_model_name} — Skin-Tone Subgroup Performance (Monk Skin Tone US)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path
