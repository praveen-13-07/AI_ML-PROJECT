"""Neural network architectures for multi-label SCIN skin attribute prediction.

Includes:
1. `CustomSkinCNN`: A beginner-friendly 4-block convolutional baseline trained from scratch.
2. `MobileNetV3Large`: Lightweight transfer learning backbone (`torchvision.models`).
3. `EfficientNet-B0`: High-accuracy transfer learning backbone (`torchvision.models`).

All models output raw logits of shape `(batch_size, num_classes)` for use with
`torch.nn.BCEWithLogitsLoss`.
"""

import torch
import torch.nn as nn
from torchvision import models


class CustomSkinCNN(nn.Module):
    """4-block Convolutional Neural Network baseline trained from scratch.

    Each block applies Conv2d -> BatchNorm2d -> ReLU -> MaxPool2d to progressively
    extract edges, textures, and local skin patterns while reducing spatial size.
    Global average pooling keeps parameter count modest to limit overfitting.
    """

    def __init__(self, num_classes: int = 5, dropout: float = 0.35) -> None:
        super().__init__()
        self.features = nn.Sequential(
            self._conv_block(3, 32),     # 224 -> 112
            self._conv_block(32, 64),    # 112 -> 56
            self._conv_block(64, 128),   # 56 -> 28
            self._conv_block(128, 256),  # 28 -> 14
        )
        self.pool = nn.AdaptiveAvgPool2d((1, 1))
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(p=dropout),
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(p=dropout),
            nn.Linear(128, num_classes),
        )

    @staticmethod
    def _conv_block(in_channels: int, out_channels: int) -> nn.Sequential:
        return nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.features(x)
        x = self.pool(x)
        return self.classifier(x)


def set_backbone_trainable(model: nn.Module, model_name: str, trainable: bool) -> None:
    """Freeze or unfreeze feature extractor weights for two-stage transfer learning."""
    if model_name == "custom_cnn":
        for param in model.parameters():
            param.requires_grad = True
        return

    if hasattr(model, "features"):
        for param in model.features.parameters():
            param.requires_grad = trainable
    if hasattr(model, "classifier"):
        for param in model.classifier.parameters():
            param.requires_grad = True


def build_model(
    model_name: str,
    num_classes: int = 5,
    pretrained: bool = True,
    dropout: float = 0.35,
) -> nn.Module:
    """Instantiate one of `custom_cnn`, `mobilenet_v3_large`, or `efficientnet_b0`."""
    if model_name == "custom_cnn":
        return CustomSkinCNN(num_classes=num_classes, dropout=dropout)

    if model_name == "mobilenet_v3_large":
        weights = (
            models.MobileNet_V3_Large_Weights.IMAGENET1K_V2 if pretrained else None
        )
        model = models.mobilenet_v3_large(weights=weights)
        in_features = model.classifier[0].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=dropout),
            nn.Linear(in_features, num_classes),
        )
        return model

    if model_name == "efficientnet_b0":
        weights = (
            models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
        )
        model = models.efficientnet_b0(weights=weights)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=dropout),
            nn.Linear(in_features, num_classes),
        )
        return model

    raise ValueError(
        f"Unsupported model_name='{model_name}'. Choose from: "
        "'custom_cnn', 'mobilenet_v3_large', 'efficientnet_b0'."
    )
