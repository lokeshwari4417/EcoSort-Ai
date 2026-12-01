"""Input file and image quality validation for uploaded images."""
from io import BytesIO
from pathlib import Path
from typing import Tuple
import numpy as np
from PIL import Image, UnidentifiedImageError

from backend.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES


class ImageValidationError(ValueError):
    """Raised when an uploaded file fails format, size, or quality checks."""


def validate_uploaded_image(filename: str, raw_bytes: bytes) -> Tuple[Image.Image, dict]:
    """Validate uploaded image bytes and return an RGB PIL Image plus metadata.

    Raises ImageValidationError with a clear user-facing message on failure.
    """
    if not filename:
        raise ImageValidationError("No file name provided.")

    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in ALLOWED_EXTENSIONS:
        allowed_str = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ImageValidationError(
            f"Unsupported file format '.{ext}'. Please upload an image ({allowed_str})."
        )

    if not raw_bytes:
        raise ImageValidationError("The uploaded file is empty.")

    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        max_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise ImageValidationError(
            f"File size exceeds the {max_mb} MB limit. Please upload a smaller image."
        )

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img.verify()
        img = Image.open(BytesIO(raw_bytes))
        rgb = img.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            "Invalid or corrupted image file. Please upload a valid JPEG, PNG, or WebP image."
        ) from exc

    width, height = rgb.size
    if width < 32 or height < 32:
        raise ImageValidationError(
            f"Image resolution ({width}x{height}) is too small. Minimum size is 32x32 pixels."
        )

    aspect_ratio = max(width / height, height / width)
    if aspect_ratio > 8.0:
        raise ImageValidationError(
            "Image aspect ratio is too extreme to classify reliably. Please crop closer to the waste item."
        )

    # Reject completely blank / flat solid-color images
    arr = np.asarray(rgb.resize((64, 64)), dtype=np.float32)
    pixel_std = float(np.std(arr))
    if pixel_std < 4.5:
        raise ImageValidationError(
            "The uploaded image appears blank or lacks visual detail. "
            "Please upload a clearer photo of a waste item."
        )

    # Non-blocking input quality warnings (lighting & focus)
    warnings = []
    mean_brightness = float(np.mean(arr))
    if mean_brightness < 45.0:
        warnings.append("Image appears quite dark; brighter lighting may improve accuracy.")
    elif mean_brightness > 225.0:
        warnings.append("Image appears overexposed; softer lighting may improve accuracy.")

    info = {
        "width": width,
        "height": height,
        "size_bytes": len(raw_bytes),
        "format": ext.upper(),
        "pixel_std": round(pixel_std, 2),
        "mean_brightness": round(mean_brightness, 1),
        "quality_warnings": warnings,
    }
    return rgb, info
