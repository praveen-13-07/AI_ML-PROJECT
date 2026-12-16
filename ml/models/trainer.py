"""Modular PyTorch training loop with GPU support, early stopping, and checkpoints.

Never touches the test split (`test.csv`). All early stopping, learning-rate
scheduling, and checkpoint selection rely strictly on validation loss (`val_loss`).
"""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import time
from typing import Any

import numpy as np
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from ml.models.architectures import set_backbone_trainable


@dataclass
class TrainConfig:
    """Configuration for training a multi-label skin attribute model."""

    model_name: str
    num_classes: int = 5
    batch_size: int = 32
    warmup_epochs: int = 5
    finetune_epochs: int = 25
    head_lr: float = 1e-3
    backbone_lr: float = 1e-4
    weight_decay: float = 1e-4
    patience: int = 6
    dropout: float = 0.35
    seed: int = 42


def _compute_quick_val_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> dict[str, float]:
    """Compute macro F1, ROC-AUC, and PR-AUC on validation predictions."""
    y_pred = (y_prob >= 0.5).astype(int)
    f1_macro = float(f1_score(y_true, y_pred, average="macro", zero_division=0))

    roc_scores: list[float] = []
    pr_scores: list[float] = []
    for col_idx in range(y_true.shape[1]):
        col_y = y_true[:, col_idx]
        col_p = y_prob[:, col_idx]
        if len(np.unique(col_y)) > 1:
            roc_scores.append(float(roc_auc_score(col_y, col_p)))
            pr_scores.append(float(average_precision_score(col_y, col_p)))

    return {
        "val_macro_f1": round(f1_macro, 4),
        "val_macro_roc_auc": round(float(np.mean(roc_scores)), 4) if roc_scores else 0.0,
        "val_macro_pr_auc": round(float(np.mean(pr_scores)), 4) if pr_scores else 0.0,
    }


def _run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    optimizer: torch.optim.Optimizer | None = None,
    scaler: torch.amp.GradScaler | None = None,
) -> tuple[float, np.ndarray, np.ndarray]:
    """Run one training or evaluation epoch and return `(mean_loss, y_true, y_prob)`."""
    is_train = optimizer is not None
    model.train() if is_train else model.eval()
    use_amp = device.type == "cuda"

    total_loss = 0.0
    total_samples = 0
    all_targets: list[np.ndarray] = []
    all_probs: list[np.ndarray] = []

    with torch.set_grad_enabled(is_train):
        for images, targets in loader:
            images = images.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)

            if is_train:
                optimizer.zero_grad(set_to_none=True)

            with torch.amp.autocast(device_type=device.type, enabled=use_amp):
                logits = model(images)
                loss = criterion(logits, targets)

            if is_train:
                if scaler is not None and use_amp:
                    scaler.scale(loss).backward()
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    loss.backward()
                    optimizer.step()

            batch_len = images.size(0)
            total_loss += float(loss.item()) * batch_len
            total_samples += batch_len

            probs = torch.sigmoid(logits.detach()).cpu().numpy()
            all_probs.append(probs)
            all_targets.append(targets.detach().cpu().numpy())

    mean_loss = total_loss / max(1, total_samples)
    return mean_loss, np.vstack(all_targets), np.vstack(all_probs)


def train_model(
    model: nn.Module,
    train_loader: DataLoader,
    val_loader: DataLoader,
    pos_weights: torch.Tensor,
    config: TrainConfig,
    save_dir: Path,
) -> dict[str, Any]:
    """Train `model` using BCEWithLogitsLoss, early stopping, and checkpointing.

    For transfer-learning models (`mobilenet_v3_large`, `efficientnet_b0`),
    Stage 1 warms up only the classification head, and Stage 2 fine-tunes the
    full network with differential learning rates.
    """
    save_dir.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weights.to(device))
    scaler = torch.amp.GradScaler("cuda") if device.type == "cuda" else None

    history: list[dict[str, Any]] = []
    best_val_loss = float("inf")
    best_epoch = 0
    epochs_without_improvement = 0
    checkpoint_path = save_dir / f"{config.model_name}_best.pt"
    start_time = time.time()

    def save_checkpoint(epoch_num: int, val_loss_val: float, val_metrics: dict[str, float]) -> None:
        torch.save(
            {
                "model_name": config.model_name,
                "model_state_dict": model.state_dict(),
                "config": asdict(config),
                "best_epoch": epoch_num,
                "best_val_loss": val_loss_val,
                "val_metrics": val_metrics,
                "pos_weights": pos_weights.cpu().tolist(),
            },
            checkpoint_path,
        )

    is_transfer = config.model_name != "custom_cnn"
    stages: list[tuple[str, int, bool]] = (
        [
            ("warmup_head", config.warmup_epochs, False),
            ("finetune_all", config.finetune_epochs, True),
        ]
        if is_transfer and config.warmup_epochs > 0
        else [("train_full", config.finetune_epochs, True)]
    )

    global_epoch = 0
    for stage_name, stage_epochs, unfreeze_backbone in stages:
        set_backbone_trainable(model, config.model_name, trainable=unfreeze_backbone)

        if is_transfer and unfreeze_backbone:
            optimizer = torch.optim.AdamW(
                [
                    {"params": model.features.parameters(), "lr": config.backbone_lr},
                    {"params": model.classifier.parameters(), "lr": config.head_lr * 0.5},
                ],
                weight_decay=config.weight_decay,
            )
        else:
            trainable_params = [p for p in model.parameters() if p.requires_grad]
            optimizer = torch.optim.AdamW(
                trainable_params, lr=config.head_lr, weight_decay=config.weight_decay
            )

        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode="min", factor=0.5, patience=2
        )
        # Reset early-stopping counter when entering fine-tuning stage.
        epochs_without_improvement = 0

        for _ in range(stage_epochs):
            global_epoch += 1
            train_loss, _, _ = _run_epoch(
                model, train_loader, criterion, device, optimizer=optimizer, scaler=scaler
            )
            val_loss, val_y, val_p = _run_epoch(
                model, val_loader, criterion, device, optimizer=None, scaler=None
            )
            val_metrics = _compute_quick_val_metrics(val_y, val_p)
            scheduler.step(val_loss)

            record = {
                "epoch": global_epoch,
                "stage": stage_name,
                "train_loss": round(train_loss, 5),
                "val_loss": round(val_loss, 5),
                **val_metrics,
                "lr": round(optimizer.param_groups[-1]["lr"], 7),
            }
            history.append(record)
            print(
                f"[{config.model_name}] Epoch {global_epoch:02d} ({stage_name}) | "
                f"train_loss={train_loss:.4f} | val_loss={val_loss:.4f} | "
                f"val_ROC={val_metrics['val_macro_roc_auc']:.4f} | "
                f"val_PR={val_metrics['val_macro_pr_auc']:.4f}",
                flush=True,
            )

            if val_loss < best_val_loss - 1e-4:
                best_val_loss = val_loss
                best_epoch = global_epoch
                epochs_without_improvement = 0
                save_checkpoint(global_epoch, val_loss, val_metrics)
            else:
                epochs_without_improvement += 1
                if stage_name != "warmup_head" and epochs_without_improvement >= config.patience:
                    print(
                        f"[{config.model_name}] Early stopping triggered at epoch {global_epoch} "
                        f"(best epoch={best_epoch}, best val_loss={best_val_loss:.4f}).",
                        flush=True,
                    )
                    break

    elapsed_sec = round(time.time() - start_time, 2)
    summary = {
        "model_name": config.model_name,
        "device_used": str(device),
        "gpu_name": torch.cuda.get_device_name(0) if device.type == "cuda" else "CPU",
        "trainable_params_final": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "total_params": sum(p.numel() for p in model.parameters()),
        "best_epoch": best_epoch,
        "best_val_loss": round(best_val_loss, 5),
        "epochs_completed": global_epoch,
        "training_seconds": elapsed_sec,
        "checkpoint_path": str(checkpoint_path),
        "config": asdict(config),
        "history": history,
    }
    (save_dir / f"{config.model_name}_history.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary
