"""Real PyTorch inference wrapper for DermaAI's best Phase 3 model.

Loads `ml/saved_models/best_model_config.json` and the validated checkpoint
(`mobilenet_v3_large_best.pt`), runs the exact Phase 3 validation/test transform,
executes on CUDA GPU when available (with CPU fallback), and returns structured,
honest multi-label predictions.
"""

import json
from pathlib import Path
from typing import Any

from PIL import Image
import torch
from torchvision import transforms

from ml.models.architectures import build_model


UNAVAILABLE_COSMETIC_PARAMETERS = [
    "Acne severity (requires dedicated acne dataset verification)",
    "Blackheads (not labeled in Google SCIN)",
    "Dark Spots (not separately labeled in Google SCIN)",
    "Enlarged Pores (not labeled in Google SCIN)",
    "Fine Lines & Wrinkles (not labeled in Google SCIN)",
    "Skin Type — Oily / Dry / Combination (cannot be determined reliably from a photo alone)",
]


class ModelNotAvailableError(RuntimeError):
    """Raised when the trained model checkpoint or config cannot be loaded."""


class SkinAnalyzerPredictor:
    """Thread-safe inference engine wrapping the best validated Phase 3 model."""

    def __init__(self, saved_models_dir: Path) -> None:
        self.saved_models_dir = saved_models_dir
        self.config_path = saved_models_dir / "best_model_config.json"
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        if not self.config_path.is_file():
            raise ModelNotAvailableError(
                f"Best model configuration file not found at {self.config_path}."
            )

        self.config: dict[str, Any] = json.loads(self.config_path.read_text(encoding="utf-8"))
        self.model_name: str = str(self.config["best_model_name"])
        self.target_columns: list[str] = list(self.config["target_columns"])
        self.image_size: int = int(self.config.get("image_size", 224))
        self.val_thresholds: dict[str, float] = dict(self.config.get("val_tuned_thresholds", {}))
        self.limitations: list[str] = list(self.config.get("limitations", []))

        raw_checkpoint_path = Path(self.config["checkpoint_path"])
        checkpoint_path = (
            raw_checkpoint_path
            if raw_checkpoint_path.is_file()
            else saved_models_dir / raw_checkpoint_path.name
        )
        if not checkpoint_path.is_file():
            # Fallback relative resolution inside `saved_models_dir`
            checkpoint_path = saved_models_dir / f"{self.model_name}_best.pt"
        if not checkpoint_path.is_file():
            raise ModelNotAvailableError(
                f"Trained model checkpoint missing: {checkpoint_path}."
            )

        try:
            ckpt = torch.load(checkpoint_path, map_location=self.device, weights_only=False)
            dropout = float(ckpt.get("config", {}).get("dropout", 0.5))
            self.model = build_model(
                model_name=self.model_name,
                num_classes=len(self.target_columns),
                pretrained=False,
                dropout=dropout,
            )
            self.model.load_state_dict(ckpt["model_state_dict"])
            self.model.to(self.device)
            self.model.eval()
            self.best_epoch = int(ckpt.get("best_epoch", 0))
        except Exception as exc:
            raise ModelNotAvailableError(
                f"Failed to load model checkpoint '{checkpoint_path.name}': {exc}"
            ) from exc

        norm = self.config.get("normalization", {})
        mean = norm.get("mean", [0.485, 0.456, 0.406])
        std = norm.get("std", [0.229, 0.224, 0.225])

        # Identical preprocessing transform used during Phase 3 validation/testing.
        self.transform = transforms.Compose(
            [
                transforms.Resize((self.image_size, self.image_size)),
                transforms.ToTensor(),
                transforms.Normalize(mean=mean, std=std),
            ]
        )

    @torch.no_grad()
    def predict_image(self, rgb_image: Image.Image) -> dict[str, Any]:
        """Run multi-label inference on a validated RGB Pillow image."""
        tensor = self.transform(rgb_image).unsqueeze(0).to(self.device)
        logits = self.model(tensor)
        probs = torch.sigmoid(logits).squeeze(0).cpu().tolist()

        predictions: list[dict[str, Any]] = []
        for col_name, prob in zip(self.target_columns, probs):
            threshold = float(self.val_thresholds.get(col_name, 0.50))
            prob_rounded = round(float(prob), 4)
            is_detected = prob_rounded >= threshold
            predictions.append(
                {
                    "concern_name": col_name,
                    "probability": prob_rounded,
                    "threshold_used": threshold,
                    "is_detected": is_detected,
                    "calibrated": False,
                    "notes": (
                        "Uncalibrated sigmoid score from weighted-BCE logits; "
                        "indicative visual estimate only."
                    ),
                }
            )

        detected_names = [p["concern_name"] for p in predictions if p["is_detected"]]
        summary_text = (
            f"Observed elevated model scores for: {', '.join(detected_names)}."
            if detected_names
            else "No SCIN texture or darkening attributes exceeded their validation thresholds."
        )

        return {
            "model_name": self.model_name,
            "model_version": f"phase3-ep{self.best_epoch}",
            "device": str(self.device),
            "predictions": predictions,
            "summary_text": summary_text,
            "limitations": self.limitations,
            "unavailable_parameters": UNAVAILABLE_COSMETIC_PARAMETERS,
        }
