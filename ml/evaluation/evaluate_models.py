"""End-to-end Phase 3 evaluation script for all trained SCIN models.

Strictly selects the best model and optimal probability thresholds using
validation data (`val.csv`), then evaluates all models once on `test.csv`
including skin-tone subgroup fairness and overfitting diagnostics.
"""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from ml.evaluation.metrics import (
    assign_fitzpatrick_band,
    assign_monk_band,
    compute_multilabel_metrics,
    compute_subgroup_metrics,
    find_val_optimal_thresholds,
)
from ml.evaluation.plots import (
    plot_confusion_matrices_for_model,
    plot_model_comparison,
    plot_per_class_pr_auc,
    plot_skin_tone_fairness,
    plot_training_curves,
)
from ml.models.architectures import build_model
from ml.models.dataset import (
    IMAGENET_MEAN,
    IMAGENET_STD,
    IMAGE_SIZE,
    SCIN_TARGET_COLUMNS,
    build_dataloaders,
)


MODEL_NAMES = ["custom_cnn", "mobilenet_v3_large", "efficientnet_b0"]


@torch.no_grad()
def predict_loader(
    model: torch.nn.Module,
    loader: torch.utils.data.DataLoader,
    device: torch.device,
) -> tuple[np.ndarray, np.ndarray]:
    """Run deterministic inference over a DataLoader and return `(y_true, y_prob)`."""
    model.eval()
    all_targets: list[np.ndarray] = []
    all_probs: list[np.ndarray] = []
    for images, targets in loader:
        images = images.to(device, non_blocking=True)
        logits = model(images)
        probs = torch.sigmoid(logits).cpu().numpy()
        all_probs.append(probs)
        all_targets.append(targets.numpy())
    return np.vstack(all_targets), np.vstack(all_probs)


def evaluate_all_models(
    processed_dir: Path,
    saved_models_dir: Path,
    eval_output_dir: Path,
) -> dict[str, Any]:
    """Load saved checkpoints, evaluate val/test splits, and generate plots."""
    eval_output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = eval_output_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_loader, val_loader, test_loader, _ = build_dataloaders(
        processed_dir=processed_dir, batch_size=32
    )
    test_meta_df = pd.read_csv(processed_dir / "test.csv")

    histories: dict[str, dict[str, Any]] = {}
    model_reports: dict[str, dict[str, Any]] = {}

    for model_name in MODEL_NAMES:
        ckpt_path = saved_models_dir / f"{model_name}_best.pt"
        hist_path = saved_models_dir / f"{model_name}_history.json"
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Checkpoint missing: {ckpt_path}")

        ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
        histories[model_name] = json.loads(hist_path.read_text(encoding="utf-8"))

        model = build_model(
            model_name=model_name,
            num_classes=len(SCIN_TARGET_COLUMNS),
            pretrained=False,
            dropout=ckpt["config"].get("dropout", 0.35),
        )
        model.load_state_dict(ckpt["model_state_dict"])
        model = model.to(device)

        # Predict on train (overfitting check), val (selection), and test (final report).
        train_y, train_p = predict_loader(model, train_loader, device)
        val_y, val_p = predict_loader(model, val_loader, device)
        test_y, test_p = predict_loader(model, test_loader, device)

        train_metrics_05 = compute_multilabel_metrics(
            train_y, train_p, SCIN_TARGET_COLUMNS, thresholds=0.5
        )
        val_metrics_05 = compute_multilabel_metrics(
            val_y, val_p, SCIN_TARGET_COLUMNS, thresholds=0.5
        )
        val_thresholds = find_val_optimal_thresholds(val_y, val_p, SCIN_TARGET_COLUMNS)
        test_metrics_05 = compute_multilabel_metrics(
            test_y, test_p, SCIN_TARGET_COLUMNS, thresholds=0.5
        )
        test_metrics_val_thr = compute_multilabel_metrics(
            test_y, test_p, SCIN_TARGET_COLUMNS, thresholds=val_thresholds
        )

        # Skin-tone subgroup evaluation on test set.
        monk_subgroups = compute_subgroup_metrics(
            test_meta_df,
            test_y,
            test_p,
            SCIN_TARGET_COLUMNS,
            group_col_fn=assign_monk_band,
            source_col="monk_skin_tone_us",
            min_samples=15,
        )
        fitz_subgroups = compute_subgroup_metrics(
            test_meta_df,
            test_y,
            test_p,
            SCIN_TARGET_COLUMNS,
            group_col_fn=assign_fitzpatrick_band,
            source_col="fitzpatrick_skin_type",
            min_samples=15,
        )

        # Plot per-model confusion matrices.
        cm_path = figures_dir / f"{model_name}_confusion_matrices.png"
        plot_confusion_matrices_for_model(
            model_name, test_metrics_05["per_class"], SCIN_TARGET_COLUMNS, cm_path
        )

        best_ep_row = next(
            (r for r in histories[model_name]["history"] if r["epoch"] == ckpt["best_epoch"]),
            {},
        )
        model_reports[model_name] = {
            "best_epoch": ckpt["best_epoch"],
            "best_val_loss": round(float(ckpt["best_val_loss"]), 5),
            "train_loss_at_best_epoch": best_ep_row.get("train_loss"),
            "train_macro_roc_auc_eval": train_metrics_05["macro"]["roc_auc"],
            "val_at_0_5": val_metrics_05,
            "val_tuned_thresholds": val_thresholds,
            "test_at_0_5": test_metrics_05,
            "test_at_val_thresholds": test_metrics_val_thr,
            "test_subgroups_monk": monk_subgroups,
            "test_subgroups_fitzpatrick": fitz_subgroups,
            "confusion_matrix_figure": str(cm_path),
        }

    # Select best model STRICTLY on validation PR-AUC (primary for imbalanced data), tie-break on val_loss.
    best_model_name = max(
        MODEL_NAMES,
        key=lambda m: (
            model_reports[m]["val_at_0_5"]["macro"]["pr_auc"] or 0.0,
            -(model_reports[m]["best_val_loss"]),
        ),
    )

    # Generate cross-model & fairness comparison visualizations.
    curves_fig = plot_training_curves(histories, figures_dir / "training_curves.png")
    comp_fig = plot_model_comparison(model_reports, figures_dir / "model_comparison_macro.png")
    per_class_fig = plot_per_class_pr_auc(
        model_reports, SCIN_TARGET_COLUMNS, figures_dir / "per_class_pr_roc_auc.png"
    )
    fairness_fig = plot_skin_tone_fairness(
        best_model_name,
        model_reports[best_model_name]["test_subgroups_monk"],
        figures_dir / "best_model_skin_tone_fairness.png",
    )

    best_config = {
        "best_model_name": best_model_name,
        "selection_criterion": "Highest validation macro PR-AUC (with lowest val_loss tie-breaker); test split never used for selection.",
        "checkpoint_path": str((saved_models_dir / f"{best_model_name}_best.pt").as_posix()),
        "target_columns": SCIN_TARGET_COLUMNS,
        "image_size": IMAGE_SIZE,
        "normalization": {"mean": IMAGENET_MEAN, "std": IMAGENET_STD},
        "default_threshold": 0.50,
        "val_tuned_thresholds": model_reports[best_model_name]["val_tuned_thresholds"],
        "validation_macro_metrics": model_reports[best_model_name]["val_at_0_5"]["macro"],
        "held_out_test_macro_metrics": model_reports[best_model_name]["test_at_0_5"]["macro"],
        "limitations": [
            "Trained strictly on Google SCIN head-or-neck images for 5 observable texture/darkening attributes.",
            "Does NOT predict oily, dry, or combination skin type.",
            "Does NOT predict blackheads, enlarged pores, or wrinkles (unavailable in SCIN).",
            "Cosmetic skin observation only; never a medical diagnosis.",
        ],
    }
    (saved_models_dir / "best_model_config.json").write_text(
        json.dumps(best_config, indent=2), encoding="utf-8"
    )

    full_report = {
        "best_model_selected_on_val": best_model_name,
        "target_columns": SCIN_TARGET_COLUMNS,
        "figures": {
            "training_curves": str(curves_fig),
            "model_comparison_macro": str(comp_fig),
            "per_class_pr_roc_auc": str(per_class_fig),
            "skin_tone_fairness": str(fairness_fig),
        },
        "models": model_reports,
    }
    (eval_output_dir / "evaluation_report.json").write_text(
        json.dumps(full_report, indent=2), encoding="utf-8"
    )
    return full_report


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    report = evaluate_all_models(
        processed_dir=project_root / "ml" / "data" / "processed" / "scin_head_neck",
        saved_models_dir=project_root / "ml" / "saved_models",
        eval_output_dir=project_root / "ml" / "evaluation",
    )
    print("Best model (selected on val):", report["best_model_selected_on_val"])
    for m_name, m_rep in report["models"].items():
        print(
            f"  {m_name}: val_loss={m_rep['best_val_loss']}, "
            f"test_macro_0.5={m_rep['test_at_0_5']['macro']}, "
            f"test_macro_val_thr={m_rep['test_at_val_thresholds']['macro']}"
        )
