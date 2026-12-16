"""Image quality, corruption, duplicate hashing, and face detection utilities.

Uses Pillow (PIL) and OpenCV (cv2) to audit raw facial/skin images consistently
before dataset splitting and model training.
"""

from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path
import threading

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


# Use thread-local OpenCV Haar cascades so concurrent audits are thread-safe.
_HAAR_CASCADE_PATH = str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
_CASCADE_CLS = getattr(cv2, "CascadeClassifier", None)
_THREAD_LOCAL = threading.local()


def _get_face_cascade():
    """Return a per-thread Haar cascade classifier instance."""
    cascade = getattr(_THREAD_LOCAL, "face_cascade", None)
    if cascade is None and _CASCADE_CLS is not None:
        cascade = _CASCADE_CLS(_HAAR_CASCADE_PATH)
        _THREAD_LOCAL.face_cascade = cascade
    return cascade


@dataclass
class ImageAuditResult:
    """Structured audit metrics for a single image file."""

    is_valid: bool
    error_reason: str
    width: int
    height: int
    aspect_ratio: float
    color_mode: str
    file_size_bytes: int
    md5_hash: str
    dhash_hex: str
    blur_laplacian_var: float
    brightness_mean: float
    contrast_std: float
    detected_faces_count: int


def compute_md5(file_path: Path) -> str:
    """Compute exact file MD5 hash to detect identical duplicate image files."""
    hasher = hashlib.md5()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_dhash(pil_image: Image.Image, hash_size: int = 8) -> str:
    """Compute a 64-bit difference hash (dHash) to detect near-duplicate images.

    Beginner explanation:
    dHash shrinks the image to (hash_size + 1) x hash_size grayscale pixels
    and checks whether each pixel is brighter than its neighbor to the right.
    Near-identical crops or re-compressed copies produce the exact same dHash.
    """
    gray = pil_image.convert("L").resize(
        (hash_size + 1, hash_size), Image.Resampling.LANCZOS
    )
    pixels = np.asarray(gray, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    bits = "".join("1" if val else "0" for val in diff.flatten())
    return f"{int(bits, 2):0{hash_size * hash_size // 4}x}"


def audit_image_file(file_path: Path) -> ImageAuditResult:
    """Inspect a single image for corruption, dimensions, hashes, and quality."""
    if not file_path.exists():
        return ImageAuditResult(
            is_valid=False,
            error_reason="file_missing",
            width=0,
            height=0,
            aspect_ratio=0.0,
            color_mode="",
            file_size_bytes=0,
            md5_hash="",
            dhash_hex="",
            blur_laplacian_var=0.0,
            brightness_mean=0.0,
            contrast_std=0.0,
            detected_faces_count=0,
        )

    file_size = file_path.stat().st_size
    if file_size == 0:
        return ImageAuditResult(
            is_valid=False,
            error_reason="empty_file",
            width=0,
            height=0,
            aspect_ratio=0.0,
            color_mode="",
            file_size_bytes=0,
            md5_hash="",
            dhash_hex="",
            blur_laplacian_var=0.0,
            brightness_mean=0.0,
            contrast_std=0.0,
            detected_faces_count=0,
        )

    try:
        with Image.open(file_path) as img:
            # Verify file integrity first, then reopen/load pixels safely.
            img.verify()

        with Image.open(file_path) as img:
            img = ImageOps.exif_transpose(img)
            color_mode = img.mode
            rgb_img = img.convert("RGB")
            width, height = rgb_img.size
            if width <= 0 or height <= 0:
                raise ValueError("zero_dimensions")

            dhash_hex = compute_dhash(rgb_img)
            rgb_array = np.asarray(rgb_img, dtype=np.uint8)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        return ImageAuditResult(
            is_valid=False,
            error_reason=f"corrupted_image:{exc.__class__.__name__}",
            width=0,
            height=0,
            aspect_ratio=0.0,
            color_mode="",
            file_size_bytes=file_size,
            md5_hash="",
            dhash_hex="",
            blur_laplacian_var=0.0,
            brightness_mean=0.0,
            contrast_std=0.0,
            detected_faces_count=0,
        )

    # Convert RGB -> Grayscale using OpenCV for blur, lighting, and face checks.
    gray = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2GRAY)
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_mean = float(gray.mean())
    contrast_std = float(gray.std())

    faces_count = 0
    face_cascade = _get_face_cascade()
    if face_cascade is not None and not face_cascade.empty():
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(40, 40),
        )
        faces_count = int(len(faces))

    return ImageAuditResult(
        is_valid=True,
        error_reason="",
        width=width,
        height=height,
        aspect_ratio=round(width / height, 4),
        color_mode=color_mode,
        file_size_bytes=file_size,
        md5_hash=compute_md5(file_path),
        dhash_hex=dhash_hex,
        blur_laplacian_var=round(blur_var, 2),
        brightness_mean=round(brightness_mean, 2),
        contrast_std=round(contrast_std, 2),
        detected_faces_count=faces_count,
    )


def audit_result_to_dict(result: ImageAuditResult) -> dict[str, object]:
    """Convert an ImageAuditResult dataclass to a plain dictionary."""
    return asdict(result)
