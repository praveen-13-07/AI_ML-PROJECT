"""Phase 3 tests for architectures, class weights, metrics, and saved model artifacts."""

from pathlib import Path

import numpy as np
import pandas as pd
import torch

from ml.evaluation.metrics import compute_multilabel_metrics, find_val_optimal_thresholds
from ml.models.architectures import build_model, set_backbone_trainable
from ml.models.dataset import SCIN_TARGET_COLUMNS, compute_pos_weights


def test_custom_cnn_and_backbones_forward_pass_shapes() -> None:
    """Verify all three architectures accept (B, 3, 224, 224) and output (B, 5) logits."""
    dummy_input = torch.randn(2, 3, 224, 224)
    for model_name in ["custom_cnn", "mobilenet_v3_large", "efficientnet_b0"]:
        model = build_model(model_name=model_name, num_classes=5, pretrained=False)
        model.eval()
        with torch.no_grad():
            logits = model(dummy_input)
        assert logits.shape == (2, 5), f"Unexpected output shape for {model_name}: {logits.shape}"


def test_transfer_backbone_freeze_and_unfreeze() -> None:
    """Verify freezing disables backbone gradients while keeping classifier trainable."""
    model = build_model("mobilenet_v3_large", num_classes=5, pretrained=False)
    set_backbone_trainable(model, "mobilenet_v3_large", trainable=False)
    assert all(not p.requires_grad for p in model.features.parameters())
    assert all(p.requires_grad for p in model.classifier.parameters())

    set_backbone_trainable(model, "mobilenet_v3_large", trainable=True)
    assert all(p.requires_grad for p in model.features.parameters())


def test_compute_pos_weights_matches_neg_over_pos() -> None:
    """Verify `pos_weight` matches negative/positive ratio on training rows."""
    df = pd.DataFrame(
        {
            "textures_raised_or_bumpy": [1, 1, 1, 0],  # 1/3 = 0.3333
            "textures_rough_or_flaky": [1, 0, 0, 0],   # 3/1 = 3.0
            "textures_flat": [1, 1, 0, 0],             # 2/2 = 1.0
            "textures_fluid_filled": [1, 0, 0, 0],     # 3/1 = 3.0
            "symptom_darkening": [1, 0, 0, 0],         # 3/1 = 3.0
        }
    )
    weights = compute_pos_weights(df, SCIN_TARGET_COLUMNS)
    expected = torch.tensor([1.0 / 3.0, 3.0, 1.0, 3.0, 3.0], dtype=torch.float32)
    assert torch.allclose(weights, expected, atol=1e-4)


def test_multilabel_metrics_and_threshold_search() -> None:
    """Verify metric calculation and validation threshold tuning on synthetic outputs."""
    y_true = np.array(
        [
            [1, 0, 1, 0, 0],
            [1, 1, 0, 0, 1],
            [0, 1, 0, 1, 0],
            [0, 0, 1, 1, 0],
        ]
    )
    y_prob = np.array(
        [
            [0.9, 0.1, 0.8, 0.2, 0.1],
            [0.85, 0.8, 0.1, 0.1, 0.75],
            [0.2, 0.9, 0.1, 0.85, 0.2],
            [0.15, 0.2, 0.7, 0.9, 0.1],
        ]
    )
    thresholds = find_val_optimal_thresholds(y_true, y_prob, SCIN_TARGET_COLUMNS)
    report = compute_multilabel_metrics(y_true, y_prob, SCIN_TARGET_COLUMNS, thresholds=thresholds)
    assert report["macro"]["roc_auc"] == 1.0
    assert report["macro"]["pr_auc"] == 1.0
    assert report["macro"]["f1"] == 1.0


def test_saved_phase3_checkpoints_and_reports_exist() -> None:
    """Verify all 3 trained checkpoints, evaluation report, and best config exist."""
    import json

    project_root = Path(__file__).resolve().parents[1]
    saved_dir = project_root / "ml" / "saved_models"
    eval_dir = project_root / "ml" / "evaluation"

    for name in ["custom_cnn", "mobilenet_v3_large", "efficientnet_b0"]:
        assert (saved_dir / f"{name}_best.pt").is_file()
        assert (saved_dir / f"{name}_history.json").is_file()
        assert (eval_dir / "figures" / f"{name}_confusion_matrices.png").is_file()

    best_cfg = json.loads((saved_dir / "best_model_config.json").read_text(encoding="utf-8"))
    assert best_cfg["best_model_name"] == "mobilenet_v3_large"
    assert len(best_cfg["target_columns"]) == 5

    eval_rep = json.loads((eval_dir / "evaluation_report.json").read_text(encoding="utf-8"))
    assert eval_rep["best_model_selected_on_val"] == "mobilenet_v3_large"

