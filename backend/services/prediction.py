"""Model loading, inference, and Unknown/OOD image rejection."""
import threading
from typing import Dict, List, Optional
import numpy as np
from PIL import Image
import tensorflow as tf

from backend.config import (
    CLASS_NAMES_PATH,
    CONFIDENCE_THRESHOLD,
    ENTROPY_THRESHOLD,
    FEATURE_SIMILARITY_THRESHOLD,
    MARGIN_THRESHOLD,
    MODEL_METADATA_PATH,
    MODEL_PATH,
    OOD_CENTROIDS_PATH,
    TARGET_CLASSES,
)
from backend.services.disposal_guide import get_disposal_guide_for_category
from backend.services.image_preprocessing import preprocess_pil_image
from backend.utils.helpers import get_logger, read_json

logger = get_logger(__name__)

UNKNOWN_REJECTION_MESSAGE = (
    "Unable to confidently identify this image as one of the supported waste "
    "categories. Please upload a clearer image of an individual waste item."
)


class WastePredictionService:
    """Thread-safe singleton service for model loading and inference."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model: Optional[tf.keras.Model] = None
        self._dual_model: Optional[tf.keras.Model] = None
        self._centroids: Optional[Dict[str, np.ndarray]] = None
        self._class_names: List[str] = list(TARGET_CLASSES)
        self._load_error: Optional[str] = None

    def is_model_available(self) -> bool:
        return MODEL_PATH.exists()

    def is_model_loaded(self) -> bool:
        return self._model is not None

    def load_model(self, force_reload: bool = False) -> bool:
        with self._lock:
            if self._model is not None and not force_reload:
                return True
            if not MODEL_PATH.exists():
                self._load_error = f"Trained model file not found at {MODEL_PATH.name}."
                logger.warning("Trained model file not found at %s.", MODEL_PATH)
                return False
            try:
                logger.info("Loading trained model from %s ...", MODEL_PATH)
                self._model = tf.keras.models.load_model(MODEL_PATH)
                self._load_error = None
            except Exception as exc:
                self._model = None
                self._dual_model = None
                self._load_error = f"Failed to load model: {exc}"
                logger.exception("Model load failed: %s", exc)
                return False
            try:
                feat_layer = self._model.get_layer("global_avg_pool").output
                self._dual_model = tf.keras.Model(
                    inputs=self._model.input,
                    outputs=[self._model.output, feat_layer],
                )
            except Exception:
                self._dual_model = None

            raw_centroids = read_json(OOD_CENTROIDS_PATH)
            if isinstance(raw_centroids, dict) and raw_centroids:
                self._centroids = {
                    k: np.asarray(v, dtype=np.float64) for k, v in raw_centroids.items()
                }
            else:
                self._centroids = None

            saved_classes = read_json(CLASS_NAMES_PATH)
            if isinstance(saved_classes, list) and len(saved_classes) > 0:
                self._class_names = saved_classes
            else:
                self._class_names = list(TARGET_CLASSES)
            logger.info("Model loaded successfully (%d classes).", len(self._class_names))
            return True

    def get_model_status(self) -> Dict:
        metadata = read_json(MODEL_METADATA_PATH, {})
        return {
            "model_available": self.is_model_available(),
            "model_loaded": self.is_model_loaded(),
            "load_error": self._load_error,
            "model_path": str(MODEL_PATH.name),
            "classes": self._class_names,
            "num_classes": len(self._class_names),
            "trained_at": metadata.get("trained_at"),
            "version": metadata.get("version"),
            "test_accuracy": metadata.get("evaluation", {}).get("test_accuracy"),
        }

    def predict(self, image: Image.Image) -> Dict:
        """Run inference and apply multi-signal Unknown/OOD rejection."""
        if not self.load_model():
            raise FileNotFoundError(
                "No trained model is available yet. Please run model training first."
            )

        input_tensor = preprocess_pil_image(image)
        feature_vec: Optional[np.ndarray] = None
        with self._lock:
            if self._dual_model is not None:
                probs_out, feat_out = self._dual_model.predict(input_tensor, verbose=0)
                probs = probs_out[0]
                feature_vec = np.asarray(feat_out[0], dtype=np.float64)
            else:
                probs = self._model.predict(input_tensor, verbose=0)[0]

        probs = np.asarray(probs, dtype=np.float64)
        # Ensure valid probability distribution
        probs = np.clip(probs, 1e-12, 1.0)
        probs = probs / np.sum(probs)

        sorted_indices = np.argsort(probs)[::-1]
        top1_idx = int(sorted_indices[0])
        top2_idx = int(sorted_indices[1]) if len(sorted_indices) > 1 else top1_idx

        top1_prob = float(probs[top1_idx])
        top2_prob = float(probs[top2_idx])
        margin = top1_prob - top2_prob
        entropy = float(-np.sum(probs * np.log(probs + 1e-12)))

        ranked_predictions = [
            {
                "category": self._class_names[int(i)],
                "confidence": round(float(probs[int(i)]), 4),
                "confidence_percent": round(float(probs[int(i)]) * 100.0, 2),
            }
            for i in sorted_indices
        ]

        # Multi-signal rejection check (not solely relying on raw softmax score)
        rejection_reasons: List[str] = []
        if top1_prob < CONFIDENCE_THRESHOLD:
            rejection_reasons.append(
                f"Low top-1 confidence ({top1_prob:.1%} < {CONFIDENCE_THRESHOLD:.0%})"
            )
        if margin < MARGIN_THRESHOLD:
            rejection_reasons.append(
                f"Ambiguous margin between top predictions ({margin:.1%} < {MARGIN_THRESHOLD:.0%})"
            )
        if entropy > ENTROPY_THRESHOLD:
            rejection_reasons.append(
                f"High prediction uncertainty (entropy {entropy:.2f} > {ENTROPY_THRESHOLD:.2f})"
            )

        predicted_candidate = self._class_names[top1_idx]
        if feature_vec is not None and self._centroids and predicted_candidate in self._centroids:
            norm = np.linalg.norm(feature_vec) + 1e-12
            unit_feat = feature_vec / norm
            cos_sim = float(np.dot(unit_feat, self._centroids[predicted_candidate]))
            if cos_sim < FEATURE_SIMILARITY_THRESHOLD:
                rejection_reasons.append(
                    f"Out-of-distribution visual features (similarity {cos_sim:.2f} < {FEATURE_SIMILARITY_THRESHOLD:.2f})"
                )

        is_unknown = len(rejection_reasons) > 0

        if is_unknown:
            return {
                "status": "rejected_unknown",
                "is_unknown": True,
                "predicted_category": "Unknown",
                "confidence": None,
                "confidence_percent": None,
                "unverified_candidate": {
                    "category": predicted_candidate,
                    "probability": round(top1_prob, 4),
                    "probability_percent": round(top1_prob * 100.0, 2),
                },
                "margin": round(margin, 4),
                "entropy": round(entropy, 4),
                "message": UNKNOWN_REJECTION_MESSAGE,
                "rejection_reasons": rejection_reasons,
                "alternatives": [],
                "raw_top_candidates": ranked_predictions[:3],
                "disposal_guide": None,
            }

        predicted_category = self._class_names[top1_idx]
        guide = get_disposal_guide_for_category(predicted_category)

        return {
            "status": "classified",
            "is_unknown": False,
            "predicted_category": predicted_category,
            "confidence": round(top1_prob, 4),
            "confidence_percent": round(top1_prob * 100.0, 2),
            "unverified_candidate": None,
            "margin": round(margin, 4),
            "entropy": round(entropy, 4),
            "message": f"Classified as {predicted_category} with {top1_prob:.1%} confidence.",
            "alternatives": ranked_predictions[1:4],
            "raw_top_candidates": ranked_predictions[:3],
            "disposal_guide": guide,
        }


prediction_service = WastePredictionService()
