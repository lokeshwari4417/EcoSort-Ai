"""Model evaluation on the independent test set and report generation."""
from pathlib import Path
from typing import Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import tensorflow as tf

from backend.config import EVALUATION_REPORT_PATH, MODEL_PATH, REPORTS_DIR, TARGET_CLASSES
from backend.utils.helpers import get_logger, write_json

logger = get_logger(__name__)


def _save_confusion_matrix_plot(
    cm: np.ndarray, class_names: List[str], out_path: Path
) -> None:
    fig, ax = plt.subplots(figsize=(8, 6.5))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Greens)
    ax.figure.colorbar(im, ax=ax)
    ax.set(
        xticks=np.arange(len(class_names)),
        yticks=np.arange(len(class_names)),
        xticklabels=class_names,
        yticklabels=class_names,
        ylabel="True Category",
        xlabel="Predicted Category",
        title="EcoSort AI — Test Set Confusion Matrix",
    )
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right", rotation_mode="anchor")

    thresh = cm.max() / 2.0 if cm.size else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j,
                i,
                format(cm[i, j], "d"),
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "#172B24",
                fontsize=9,
            )
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def evaluate_model(
    test_ds: tf.data.Dataset,
    model_path: Path = MODEL_PATH,
    class_names: List[str] = TARGET_CLASSES,
) -> Dict:
    """Evaluate the saved model on test_ds and write evaluation_report.json."""
    logger.info("Evaluating model at %s on test set...", model_path)
    model = tf.keras.models.load_model(model_path)

    y_true: List[int] = []
    y_pred_probs: List[np.ndarray] = []

    for batch_images, batch_labels in test_ds:
        preds = model.predict(batch_images, verbose=0)
        y_pred_probs.append(preds)
        y_true.extend(np.argmax(batch_labels.numpy(), axis=1).tolist())

    probs = np.concatenate(y_pred_probs, axis=0)
    y_pred = np.argmax(probs, axis=1).tolist()

    acc = float(accuracy_score(y_true, y_pred))
    report_dict = classification_report(
        y_true,
        y_pred,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names))))

    cm_plot_path = REPORTS_DIR / "confusion_matrix.png"
    _save_confusion_matrix_plot(cm, class_names, cm_plot_path)

    per_class = {}
    for cls_name in class_names:
        cls_metrics = report_dict.get(cls_name, {})
        per_class[cls_name] = {
            "precision": round(float(cls_metrics.get("precision", 0.0)), 4),
            "recall": round(float(cls_metrics.get("recall", 0.0)), 4),
            "f1_score": round(float(cls_metrics.get("f1-score", 0.0)), 4),
            "support": int(cls_metrics.get("support", 0)),
        }

    weighted = report_dict.get("weighted avg", {})
    macro = report_dict.get("macro avg", {})

    evaluation_report = {
        "test_samples": len(y_true),
        "test_accuracy": round(acc, 4),
        "weighted_precision": round(float(weighted.get("precision", 0.0)), 4),
        "weighted_recall": round(float(weighted.get("recall", 0.0)), 4),
        "weighted_f1": round(float(weighted.get("f1-score", 0.0)), 4),
        "macro_precision": round(float(macro.get("precision", 0.0)), 4),
        "macro_recall": round(float(macro.get("recall", 0.0)), 4),
        "macro_f1": round(float(macro.get("f1-score", 0.0)), 4),
        "per_class": per_class,
        "confusion_matrix": cm.tolist(),
        "class_names": class_names,
        "confusion_matrix_image": str(cm_plot_path.name),
    }

    write_json(EVALUATION_REPORT_PATH, evaluation_report)
    logger.info(
        "Evaluation complete: Test Accuracy = %.4f, Weighted F1 = %.4f",
        acc,
        evaluation_report["weighted_f1"],
    )
    return evaluation_report
