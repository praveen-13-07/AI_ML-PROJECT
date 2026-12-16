"""Consistent image upload validation and quality gate for DermaAI inference.

Validates uploaded file type, size, image integrity (Pillow), resolution,
sharpness (OpenCV Laplacian variance), lighting (mean grayscale brightness),
and facial presence (OpenCV Haar cascade) before passing an image to PyTorch.
"""

from dataclasses import asdict, dataclass
from io import BytesIO
from pathlib import Path
import threading
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png"}
MIN_DIMENSION_PX = 64
MIN_BLUR_LAPLACIAN_VAR = 5.0
MIN_BRIGHTNESS = 15.0
MAX_BRIGHTNESS = 245.0

_HAAR_CASCADE_PATH = str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
_CASCADE_CLS = getattr(cv2, "CascadeClassifier", None)
_THREAD_LOCAL = threading.local()


def _get_face_cascade():
    """Return a thread-local Haar cascade classifier for face detection."""
    cascade = getattr(_THREAD_LOCAL, "face_cascade", None)
    if cascade is None and _CASCADE_CLS is not None:
        cascade = _CASCADE_CLS(_HAAR_CASCADE_PATH)
        _THREAD_LOCAL.face_cascade = cascade
    return cascade


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails format, size, or quality checks."""

    def __init__(self, message: str, status_code: int = 400, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}


@dataclass
class ValidatedImageResult:
    """Validated RGB Pillow image together with quality metrics."""

    rgb_image: Image.Image
    width: int
    height: int
    file_size_bytes: int
    blur_laplacian_var: float
    brightness_mean: float
    contrast_std: float
    detected_faces_count: int
    warnings: list[str]

    def quality_dict(self) -> dict[str, Any]:
        """Return JSON-serializable quality metrics."""
        payload = asdict(self)
        payload.pop("rgb_image", None)
        return payload


def validate_and_assess_image(
    file_bytes: bytes,
    filename: str | None = None,
    content_type: str | None = None,
    max_size_mb: int = 10,
    require_face: bool = True,
) -> ValidatedImageResult:
    """Validate raw uploaded bytes and assess image quality for ML inference."""
    if not file_bytes:
        raise ImageValidationError("Uploaded file is empty.", status_code=400)

    max_bytes = max_size_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise ImageValidationError(
            f"Uploaded image exceeds the maximum allowed size of {max_size_mb} MB.",
            status_code=413,
        )

    if filename:
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ImageValidationError(
                f"Unsupported file extension '{ext}'. Accepted formats: JPG, JPEG, PNG.",
                status_code=400,
            )

    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise ImageValidationError(
            f"Unsupported content type '{content_type}'. Accepted types: image/jpeg, image/png.",
            status_code=400,
        )

    try:
        with Image.open(BytesIO(file_bytes)) as img:
            img_format = (img.format or "").upper()
            img.verify()
        if img_format not in {"JPEG", "PNG"}:
            raise ImageValidationError(
                f"Unsupported image format '{img_format or 'unknown'}'. Please upload JPG or PNG.",
                status_code=400,
            )
        with Image.open(BytesIO(file_bytes)) as img:
            rgb_image = ImageOps.exif_transpose(img).convert("RGB")
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            f"Invalid or corrupted image file: {exc.__class__.__name__}.",
            status_code=400,
        ) from exc

    width, height = rgb_image.size
    if width < MIN_DIMENSION_PX or height < MIN_DIMENSION_PX:
        raise ImageValidationError(
            f"Image resolution ({width}x{height}) is too small. Minimum required is {MIN_DIMENSION_PX}x{MIN_DIMENSION_PX}px.",
            status_code=422,
        )

    rgb_array = np.asarray(rgb_image, dtype=np.uint8)
    gray = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2GRAY)

    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_mean = float(gray.mean())
    contrast_std = float(gray.std())

    if blur_var < MIN_BLUR_LAPLACIAN_VAR:
        raise ImageValidationError(
            f"Image is too blurry for reliable analysis (sharpness={blur_var:.1f} < {MIN_BLUR_LAPLACIAN_VAR}). Please upload a sharper photo.",
            status_code=422,
            details={"blur_laplacian_var": round(blur_var, 2)},
        )

    if brightness_mean < MIN_BRIGHTNESS or brightness_mean > MAX_BRIGHTNESS:
        raise ImageValidationError(
            f"Image lighting is out of range (brightness={brightness_mean:.1f}). Please retake the photo in even, natural lighting.",
            status_code=422,
            details={"brightness_mean": round(brightness_mean, 2)},
        )

    faces_count = 0
    cascade = _get_face_cascade()
    if cascade is not None and not cascade.empty():
        faces = cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(40, 40),
        )
        faces_count = int(len(faces))

    if require_face and faces_count == 0:
        raise ImageValidationError(
            "No clearly detectable face was found. Please upload a clear, front-facing photo in even lighting (or enable close-up skin mode if analyzing a cheek/skin patch).",
            status_code=422,
            details={"detected_faces_count": 0},
        )

    warnings: list[str] = []
    if blur_var < 25.0:
        warnings.append("Image sharpness is slightly soft; clearer focus may improve consistency.")
    if brightness_mean < 55.0:
        warnings.append("Lighting is relatively dim; bright, even lighting is recommended.")
    elif brightness_mean > 210.0:
        warnings.append("Lighting is very bright; avoid harsh direct glare.")

    return ValidatedImageResult(
        rgb_image=rgb_image,
        width=width,
        height=height,
        file_size_bytes=len(file_bytes),
        blur_laplacian_var=round(blur_var, 2),
        brightness_mean=round(brightness_mean, 2),
        contrast_std=round(contrast_std, 2),
        detected_faces_count=faces_count,
        warnings=warnings,
    )
