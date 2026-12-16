# Model Architectures & Training (`ml/models/`)

This module implements Phase 3 multi-label classification for the five observable
SCIN attributes (`textures_raised_or_bumpy`, `textures_rough_or_flaky`,
`textures_flat`, `textures_fluid_filled`, `symptom_darkening`).

## Files
- `dataset.py`: Loads the Phase 2 leakage-free `train.csv`, `val.csv`, `test.csv` splits, applies safe training augmentations, and calculates `pos_weight` strictly from `train.csv`.
- `architectures.py`: Defines `CustomSkinCNN` (baseline), `mobilenet_v3_large`, and `efficientnet_b0`.
- `trainer.py`: CUDA-enabled training loop with `BCEWithLogitsLoss(pos_weight=...)`, two-stage transfer learning warmup + fine-tuning, `ReduceLROnPlateau`, early stopping, and checkpoint saving.
- `train_pipeline.py`: CLI entry point to train and verify the Custom CNN baseline first, followed by MobileNetV3 and EfficientNet-B0.
