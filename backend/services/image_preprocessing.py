"""Inference-only image preprocessing for EcoSort AI (no training dependencies)."""
from io import BytesIO
import numpy as np
from PIL import Image

from backend.config import IMAGE_SIZE


def preprocess_pil_image(image: Image.Image) -> np.ndarray:
    """Convert a PIL image to a [1, 224, 224, 3] float32 RGB array in [0, 255].

    Note: The trained Keras model includes a Rescaling(1/127.5, offset=-1.0)
    layer that maps [0, 255] to MobileNetV2's expected [-1, 1] range.
    """
    rgb = image.convert("RGB")
    resized = rgb.resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32)
    return np.expand_dims(arr, axis=0)


def preprocess_image_bytes(raw_bytes: bytes) -> np.ndarray:
    """Load raw image bytes and preprocess for MobileNetV2 inference."""
    with Image.open(BytesIO(raw_bytes)) as img:
        return preprocess_pil_image(img)
