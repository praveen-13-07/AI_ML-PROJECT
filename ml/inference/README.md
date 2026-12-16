# Inference Module (`ml/inference/`)

This module connects the validated Phase 3 PyTorch checkpoint to the FastAPI backend.

## Files
- `quality_gate.py`: Validates uploaded JPG/JPEG/PNG bytes, size limits, corruption (Pillow), resolution, blur (Laplacian variance), brightness, and OpenCV face detection.
- `predictor.py`: Loads `ml/saved_models/best_model_config.json` and `mobilenet_v3_large_best.pt`, applies the identical `224x224` ImageNet normalization transform from Phase 3, runs on GPU (or CPU fallback), and returns honest multi-label predictions plus explicit calibration and capability limitations.
