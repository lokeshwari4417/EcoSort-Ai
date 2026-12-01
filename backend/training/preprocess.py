"""Image preprocessing, augmentation, and TensorFlow dataset builders."""
from io import BytesIO
from pathlib import Path
from typing import Dict, Tuple, Union
import numpy as np
from PIL import Image
from sklearn.utils.class_weight import compute_class_weight
import tensorflow as tf

from backend.config import (
    BATCH_SIZE,
    IMAGE_SIZE,
    PREPARED_DATASET_DIR,
    RANDOM_SEED,
    TARGET_CLASSES,
)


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


def build_augmentation_layer() -> tf.keras.Sequential:
    """Create label-preserving data augmentation pipeline."""
    return tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.08),
            tf.keras.layers.RandomZoom(0.12),
            tf.keras.layers.RandomTranslation(0.08, 0.08),
            tf.keras.layers.RandomBrightness(0.15),
        ],
        name="waste_augmentation",
    )


def build_tf_datasets(
    prepared_dir: Path = PREPARED_DATASET_DIR,
    batch_size: int = BATCH_SIZE,
) -> Tuple[tf.data.Dataset, tf.data.Dataset, tf.data.Dataset, Dict[int, float]]:
    """Build train, validation, and test tf.data.Datasets plus class weights."""
    train_ds = tf.keras.utils.image_dataset_from_directory(
        prepared_dir / "train",
        labels="inferred",
        label_mode="categorical",
        class_names=TARGET_CLASSES,
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=True,
        seed=RANDOM_SEED,
    )

    val_ds = tf.keras.utils.image_dataset_from_directory(
        prepared_dir / "val",
        labels="inferred",
        label_mode="categorical",
        class_names=TARGET_CLASSES,
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=False,
    )

    test_ds = tf.keras.utils.image_dataset_from_directory(
        prepared_dir / "test",
        labels="inferred",
        label_mode="categorical",
        class_names=TARGET_CLASSES,
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=False,
    )

    # Compute balanced class weights from training directory
    y_train_indices = []
    for idx, cls_name in enumerate(TARGET_CLASSES):
        cls_dir = prepared_dir / "train" / cls_name
        count = sum(1 for p in cls_dir.iterdir() if p.is_file())
        y_train_indices.extend([idx] * count)

    y_arr = np.array(y_train_indices, dtype=np.int32)
    weights = compute_class_weight(
        class_weight="balanced",
        classes=np.arange(len(TARGET_CLASSES)),
        y=y_arr,
    )
    class_weight_dict = {int(i): float(w) for i, w in enumerate(weights)}

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.prefetch(buffer_size=autotune)
    val_ds = val_ds.prefetch(buffer_size=autotune)
    test_ds = test_ds.prefetch(buffer_size=autotune)

    return train_ds, val_ds, test_ds, class_weight_dict
