"""CLI training pipeline for DermaAI Phase 3 multi-label SCIN models.

Example usage:
    python -m ml.models.train_pipeline --models custom_cnn
    python -m ml.models.train_pipeline --models mobilenet_v3_large efficientnet_b0
"""

import argparse
import json
from pathlib import Path
from typing import Any

from ml.models.architectures import build_model
from ml.models.dataset import SCIN_TARGET_COLUMNS, build_dataloaders, seed_everything
from ml.models.trainer import TrainConfig, train_model


DEFAULT_MODEL_CONFIGS: dict[str, TrainConfig] = {
    "custom_cnn": TrainConfig(
        model_name="custom_cnn",
        num_classes=len(SCIN_TARGET_COLUMNS),
        batch_size=32,
        warmup_epochs=0,
        finetune_epochs=25,
        head_lr=1e-3,
        backbone_lr=1e-3,
        weight_decay=1e-4,
        patience=6,
        dropout=0.35,
        seed=42,
    ),
    "mobilenet_v3_large": TrainConfig(
        model_name="mobilenet_v3_large",
        num_classes=len(SCIN_TARGET_COLUMNS),
        batch_size=32,
        warmup_epochs=3,
        finetune_epochs=25,
        head_lr=3e-4,
        backbone_lr=5e-5,
        weight_decay=1e-2,
        patience=6,
        dropout=0.50,
        seed=42,
    ),
    "efficientnet_b0": TrainConfig(
        model_name="efficientnet_b0",
        num_classes=len(SCIN_TARGET_COLUMNS),
        batch_size=32,
        warmup_epochs=3,
        finetune_epochs=25,
        head_lr=3e-4,
        backbone_lr=5e-5,
        weight_decay=1e-2,
        patience=6,
        dropout=0.50,
        seed=42,
    ),
}


def run_training(model_names: list[str], processed_dir: Path, save_dir: Path) -> list[dict[str, Any]]:
    """Train each requested model in sequence and persist training summaries."""
    summaries: list[dict[str, Any]] = []
    for name in model_names:
        if name not in DEFAULT_MODEL_CONFIGS:
            raise ValueError(f"Unknown model '{name}'. Valid options: {list(DEFAULT_MODEL_CONFIGS)}")

        cfg = DEFAULT_MODEL_CONFIGS[name]
        seed_everything(cfg.seed)
        train_loader, val_loader, _, pos_weights = build_dataloaders(
            processed_dir=processed_dir, batch_size=cfg.batch_size
        )
        print(
            f"\n=== Training {name} | target_cols={SCIN_TARGET_COLUMNS} | "
            f"pos_weights={[round(w, 3) for w in pos_weights.tolist()]} ===",
            flush=True,
        )
        model = build_model(
            model_name=name,
            num_classes=cfg.num_classes,
            pretrained=(name != "custom_cnn"),
            dropout=cfg.dropout,
        )
        summary = train_model(
            model=model,
            train_loader=train_loader,
            val_loader=val_loader,
            pos_weights=pos_weights,
            config=cfg,
            save_dir=save_dir,
        )
        summaries.append(summary)

    return summaries


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train DermaAI SCIN multi-label models.")
    parser.add_argument(
        "--models",
        nargs="+",
        default=["custom_cnn", "mobilenet_v3_large", "efficientnet_b0"],
        help="Model names to train.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    project_root = Path(__file__).resolve().parents[2]
    proc_dir = project_root / "ml" / "data" / "processed" / "scin_head_neck"
    out_dir = project_root / "ml" / "saved_models"
    results = run_training(args.models, proc_dir, out_dir)
    compact = [
        {
            "model_name": r["model_name"],
            "best_epoch": r["best_epoch"],
            "best_val_loss": r["best_val_loss"],
            "training_seconds": r["training_seconds"],
            "gpu_name": r["gpu_name"],
        }
        for r in results
    ]
    print("\nTraining Summary:")
    print(json.dumps(compact, indent=2))
