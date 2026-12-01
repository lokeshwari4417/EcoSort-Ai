"""End-to-end MobileNetV2 transfer learning and fine-tuning pipeline."""
from datetime import datetime, timezone
from typing import Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tensorflow as tf

from backend.config import (
    BATCH_SIZE,
    CLASS_NAMES_PATH,
    FINETUNE_EPOCHS,
    FINETUNE_LEARNING_RATE,
    IMAGE_SIZE,
    INITIAL_EPOCHS,
    LEARNING_RATE,
    MODEL_METADATA_PATH,
    MODEL_PATH,
    OOD_CENTROIDS_PATH,
    PREPARED_DATASET_DIR,
    REPORTS_DIR,
    TARGET_CLASSES,
)
from backend.training.dataset_manager import prepare_datasets
from backend.training.evaluate import evaluate_model
from backend.training.preprocess import build_augmentation_layer, build_tf_datasets
from backend.training.training_status import training_status_manager
from backend.utils.helpers import get_logger, write_json

logger = get_logger(__name__)


class _LiveStatusCallback(tf.keras.callbacks.Callback):
    """Push per-epoch metrics to TrainingStatusManager."""

    def __init__(self, phase_name: str, epoch_offset: int, total_epochs: int) -> None:
        super().__init__()
        self.phase_name = phase_name
        self.epoch_offset = epoch_offset
        self.total_epochs = total_epochs

    def on_epoch_end(self, epoch: int, logs=None) -> None:
        logs = logs or {}
        global_epoch = self.epoch_offset + epoch + 1
        train_acc = logs.get("accuracy")
        val_acc = logs.get("val_accuracy")
        train_loss = logs.get("loss")
        val_loss = logs.get("val_loss")
        training_status_manager.update(
            stage=self.phase_name,
            current_epoch=global_epoch,
            total_epochs=self.total_epochs,
            train_accuracy=round(float(train_acc), 4) if train_acc is not None else None,
            val_accuracy=round(float(val_acc), 4) if val_acc is not None else None,
            train_loss=round(float(train_loss), 4) if train_loss is not None else None,
            val_loss=round(float(val_loss), 4) if val_loss is not None else None,
            message=(
                f"{self.phase_name.replace('_', ' ').title()} — "
                f"Epoch {global_epoch}/{self.total_epochs} "
                f"(val_acc: {float(val_acc or 0):.2%})"
            ),
        )


def _save_training_history_plot(history_data: Dict[str, List[float]]) -> None:
    epochs = list(range(1, len(history_data["accuracy"]) + 1))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    ax1.plot(epochs, history_data["accuracy"], label="Train Accuracy", color="#166534")
    ax1.plot(epochs, history_data["val_accuracy"], label="Val Accuracy", color="#34D399")
    ax1.set_title("Model Accuracy")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Accuracy")
    ax1.legend()
    ax1.grid(alpha=0.25)

    ax2.plot(epochs, history_data["loss"], label="Train Loss", color="#166534")
    ax2.plot(epochs, history_data["val_loss"], label="Val Loss", color="#F59E0B")
    ax2.set_title("Model Loss")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Loss")
    ax2.legend()
    ax2.grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "training_history.png", dpi=150)
    plt.close(fig)


def build_mobilenetv2_model(num_classes: int):
    """Build MobileNetV2 transfer-learning classifier."""
    inputs = tf.keras.Input(shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3), name="input_image")
    x = build_augmentation_layer()(inputs)
    # Map [0, 255] -> [-1, 1] as expected by MobileNetV2
    x = tf.keras.layers.Rescaling(scale=1.0 / 127.5, offset=-1.0, name="mobilenetv2_rescale")(x)

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D(name="global_avg_pool")(x)
    x = tf.keras.layers.Dropout(0.3, name="head_dropout")(x)
    outputs = tf.keras.layers.Dense(
        num_classes, activation="softmax", name="waste_predictions"
    )(x)

    model = tf.keras.Model(inputs=inputs, outputs=outputs, name="EcoSort_MobileNetV2")
    return model, base_model


def run_training_pipeline(force_resplit: bool = False) -> Dict:
    """Execute the full automated dataset prep, training, evaluation, and saving."""
    training_status_manager.reset_for_new_run()
    try:
        def _ds_cb(stage: str, msg: str, extra: Dict) -> None:
            training_status_manager.update(stage=stage, message=msg, **extra)

        dataset_report = prepare_datasets(
            progress_callback=_ds_cb, force_resplit=force_resplit
        )

        training_status_manager.update(
            stage="building_pipeline",
            message="Building TensorFlow data pipelines and MobileNetV2 model...",
            valid_images=dataset_report["total_valid_images"],
            num_classes=len(TARGET_CLASSES),
        )

        train_ds, val_ds, test_ds, class_weights = build_tf_datasets()
        model, base_model = build_mobilenetv2_model(len(TARGET_CLASSES))

        total_planned_epochs = INITIAL_EPOCHS + FINETUNE_EPOCHS
        training_status_manager.update(
            stage="training_initial",
            current_epoch=0,
            total_epochs=total_planned_epochs,
            message="Starting initial transfer-learning phase (frozen MobileNetV2 base)...",
        )

        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=LEARNING_RATE),
            loss="categorical_crossentropy",
            metrics=["accuracy"],
        )

        checkpoint_cb = tf.keras.callbacks.ModelCheckpoint(
            filepath=str(MODEL_PATH),
            monitor="val_accuracy",
            mode="max",
            save_best_only=True,
            verbose=1,
        )
        early_stop_1 = tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=4,
            restore_best_weights=True,
        )
        reduce_lr_1 = tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=2,
            min_lr=1e-6,
        )

        hist_1 = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=INITIAL_EPOCHS,
            class_weight=class_weights,
            callbacks=[
                checkpoint_cb,
                early_stop_1,
                reduce_lr_1,
                _LiveStatusCallback("training_initial", 0, total_planned_epochs),
            ],
            verbose=1,
        )

        epochs_done_1 = len(hist_1.history.get("accuracy", []))

        # Fine-tune top 30 layers of MobileNetV2 (keeping BatchNormalization frozen)
        training_status_manager.update(
            stage="fine_tuning",
            message="Fine-tuning top MobileNetV2 feature layers...",
        )
        base_model.trainable = True
        for layer in base_model.layers[:-30]:
            layer.trainable = False
        for layer in base_model.layers:
            if isinstance(layer, tf.keras.layers.BatchNormalization):
                layer.trainable = False

        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=FINETUNE_LEARNING_RATE),
            loss="categorical_crossentropy",
            metrics=["accuracy"],
        )

        early_stop_2 = tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=4,
            restore_best_weights=True,
        )
        reduce_lr_2 = tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=2,
            min_lr=1e-7,
        )

        hist_2 = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=FINETUNE_EPOCHS,
            class_weight=class_weights,
            callbacks=[
                checkpoint_cb,
                early_stop_2,
                reduce_lr_2,
                _LiveStatusCallback(
                    "fine_tuning", epochs_done_1, epochs_done_1 + FINETUNE_EPOCHS
                ),
            ],
            verbose=1,
        )

        # Merge training history
        combined_history = {
            "accuracy": [round(float(v), 4) for v in hist_1.history.get("accuracy", []) + hist_2.history.get("accuracy", [])],
            "val_accuracy": [round(float(v), 4) for v in hist_1.history.get("val_accuracy", []) + hist_2.history.get("val_accuracy", [])],
            "loss": [round(float(v), 4) for v in hist_1.history.get("loss", []) + hist_2.history.get("loss", [])],
            "val_loss": [round(float(v), 4) for v in hist_1.history.get("val_loss", []) + hist_2.history.get("val_loss", [])],
        }
        _save_training_history_plot(combined_history)

        training_status_manager.update(
            stage="evaluating",
            message="Evaluating best saved model on independent test set...",
        )
        eval_report = evaluate_model(test_ds, model_path=MODEL_PATH, class_names=TARGET_CLASSES)

        training_status_manager.update(
            stage="saving_model",
            message="Saving class names, OOD centroids, and model metadata...",
        )
        write_json(CLASS_NAMES_PATH, TARGET_CLASSES)

        # Compute and save penultimate-layer OOD centroids from training samples
        import numpy as np
        from PIL import Image
        from backend.training.preprocess import preprocess_pil_image

        best_model = tf.keras.models.load_model(MODEL_PATH)
        feat_extractor = tf.keras.Model(
            inputs=best_model.input,
            outputs=best_model.get_layer("global_avg_pool").output,
        )
        centroids = {}
        for cls in TARGET_CLASSES:
            embs = []
            cls_files = [
                p for p in (PREPARED_DATASET_DIR / "train" / cls).iterdir() if p.is_file()
            ][:20]
            for p in cls_files:
                with Image.open(p) as im:
                    arr = preprocess_pil_image(im)
                e = feat_extractor.predict(arr, verbose=0)[0]
                e = e / (np.linalg.norm(e) + 1e-12)
                embs.append(e)
            if embs:
                c = np.mean(embs, axis=0)
                c = c / (np.linalg.norm(c) + 1e-12)
                centroids[cls] = c.tolist()
        write_json(OOD_CENTROIDS_PATH, centroids)

        trained_at = datetime.now(timezone.utc).isoformat()
        metadata = {
            "model_name": "EcoSort AI Waste Classifier (MobileNetV2)",
            "architecture": "MobileNetV2 (ImageNet Transfer Learning + Fine-Tuning)",
            "input_shape": [IMAGE_SIZE[0], IMAGE_SIZE[1], 3],
            "classes": TARGET_CLASSES,
            "num_classes": len(TARGET_CLASSES),
            "trained_at": trained_at,
            "version": "1.0.0",
            "hyperparameters": {
                "initial_epochs": INITIAL_EPOCHS,
                "finetune_epochs": FINETUNE_EPOCHS,
                "actual_epochs_run": len(combined_history["accuracy"]),
                "batch_size": BATCH_SIZE,
                "initial_lr": LEARNING_RATE,
                "finetune_lr": FINETUNE_LEARNING_RATE,
            },
            "dataset": {
                "sources": dataset_report["sources"],
                "total_valid_images": dataset_report["total_valid_images"],
                "per_class_totals": dataset_report["per_class_totals"],
                "split_counts": dataset_report["split_counts"],
            },
            "evaluation": eval_report,
            "training_history": combined_history,
        }
        write_json(MODEL_METADATA_PATH, metadata)

        training_status_manager.update(
            is_training=False,
            stage="completed",
            message=(
                f"Training complete! Test Accuracy: {eval_report['test_accuracy']:.2%}"
            ),
            completed_at=trained_at,
            error=None,
        )
        return metadata

    except Exception as exc:
        logger.exception("Training pipeline failed: %s", exc)
        training_status_manager.update(
            is_training=False,
            stage="failed",
            message=f"Training failed: {exc}",
            error=str(exc),
        )
        raise
