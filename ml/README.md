# Machine Learning Module (`ml/`)

This package contains the complete, reproducible Computer Vision and Deep Learning pipeline for DermaAI.

## Submodules
- `data/`: Dataset downloading instructions, inventory verification, duplicate/corruption checks, and leakage-safe stratified splits.
- `notebooks/`: Exploratory Data Analysis (EDA) and training experiment notebooks.
- `models/`: Baseline CNN, MobileNetV3, and EfficientNet architectures and training loops.
- `evaluation/`: Held-out test evaluation, confusion matrices, per-class metrics, ROC-AUC, and skin-tone fairness analysis.
- `inference/`: Consistent image quality checks (blur, lighting, face detection) and trained model inference wrappers.
- `saved_models/`: Persisted model checkpoints (`.pt` / `.pth`) and training metadata.

## Scientific Honesty Rule
- No predictions are generated from untrained models.
- Only skin parameters backed by verified, evaluated datasets are enabled in inference; unsupported parameters are explicitly reported as unavailable.
