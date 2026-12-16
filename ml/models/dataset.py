"""PyTorch Dataset, transforms, and class-imbalance weight utilities for SCIN.

Reads the leakage-free splits generated in Phase 2 (`train.csv`, `val.csv`,
`test.csv`) without modifying them, applies training-only augmentations, and
computes `pos_weight` tensors strictly from the training split.
"""

from pathlib import Path
import random
from typing import Sequence

import numpy as np
import pandas as pd
from PIL import Image
import torch
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms


SCIN_TARGET_COLUMNS: list[str] = [
    "textures_raised_or_bumpy",
    "textures_rough_or_flaky",
    "textures_flat",
    "textures_fluid_filled",
    "symptom_darkening",
]

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
IMAGE_SIZE = 224


def seed_everything(seed: int = 42) -> None:
    """Fix random seeds across Python, NumPy, and PyTorch for reproducibility."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


def get_transforms(is_train: bool) -> transforms.Compose:
    """Return image transforms for training or deterministic validation/test."""
    if is_train:
        return transforms.Compose(
            [
                transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
                transforms.RandomHorizontalFlip(p=0.5),
                transforms.RandomRotation(degrees=10),
                # Keep hue and saturation untouched so redness/darkening remain accurate.
                transforms.ColorJitter(brightness=0.1, contrast=0.1),
                transforms.ToTensor(),
                transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            ]
        )
    return transforms.Compose(
        [
            transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )


def compute_pos_weights(
    train_df: pd.DataFrame,
    target_cols: Sequence[str] = SCIN_TARGET_COLUMNS,
) -> torch.Tensor:
    """Compute BCEWithLogitsLoss `pos_weight = neg_count / pos_count` on train data only.

    Beginner explanation:
    When a label is rare (e.g., 13% positive), a standard loss can ignore it.
    `pos_weight > 1` increases the penalty for missing positive examples;
    `pos_weight < 1` balances majority-positive labels (e.g., 75% positive).
    """
    weights: list[float] = []
    for col in target_cols:
        pos = float((train_df[col] == 1).sum())
        neg = float((train_df[col] == 0).sum())
        weights.append(neg / max(1.0, pos))
    return torch.tensor(weights, dtype=torch.float32)


class SCINMultiLabelDataset(Dataset):
    """PyTorch Dataset yielding `(image_tensor, multi_label_vector)` pairs."""

    def __init__(
        self,
        csv_path: Path,
        processed_dir: Path,
        target_cols: Sequence[str] = SCIN_TARGET_COLUMNS,
        transform: transforms.Compose | None = None,
        cache_in_memory: bool = True,
    ) -> None:
        self.df = pd.read_csv(csv_path)
        self.processed_dir = processed_dir
        self.target_cols = list(target_cols)
        self.transform = transform

        self.image_paths = [
            self.processed_dir / rel_path
            for rel_path in self.df["processed_rel_path"].astype(str)
        ]
        self.labels = self.df[self.target_cols].astype(np.float32).to_numpy()
        self._cached_images: list[Image.Image] | None = None
        if cache_in_memory:
            self._cached_images = []
            for p in self.image_paths:
                with Image.open(p) as img:
                    self._cached_images.append(img.convert("RGB").copy())

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        if self._cached_images is not None:
            rgb_img = self._cached_images[idx]
        else:
            with Image.open(self.image_paths[idx]) as img:
                rgb_img = img.convert("RGB")
        tensor_img = self.transform(rgb_img) if self.transform else transforms.ToTensor()(rgb_img)
        label_vec = torch.from_numpy(self.labels[idx])
        return tensor_img, label_vec


def build_dataloaders(
    processed_dir: Path,
    batch_size: int = 32,
    num_workers: int = 0,
) -> tuple[DataLoader, DataLoader, DataLoader, torch.Tensor]:
    """Build train, validation, and test DataLoaders plus train-only `pos_weight`."""
    train_csv = processed_dir / "train.csv"
    val_csv = processed_dir / "val.csv"
    test_csv = processed_dir / "test.csv"

    train_df = pd.read_csv(train_csv)
    pos_weights = compute_pos_weights(train_df)

    train_ds = SCINMultiLabelDataset(
        train_csv, processed_dir, transform=get_transforms(is_train=True)
    )
    val_ds = SCINMultiLabelDataset(
        val_csv, processed_dir, transform=get_transforms(is_train=False)
    )
    test_ds = SCINMultiLabelDataset(
        test_csv, processed_dir, transform=get_transforms(is_train=False)
    )

    pin_mem = torch.cuda.is_available()
    train_loader = DataLoader(
        train_ds,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=pin_mem,
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=pin_mem,
    )
    test_loader = DataLoader(
        test_ds,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=pin_mem,
    )
    return train_loader, val_loader, test_loader, pos_weights
