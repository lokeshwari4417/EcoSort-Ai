"""Thread-safe training status tracker persisted to JSON."""
from datetime import datetime, timezone
import threading
from typing import Any, Dict

from backend.config import TRAINING_STATUS_PATH
from backend.utils.helpers import read_json, write_json


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


DEFAULT_STATUS: Dict[str, Any] = {
    "is_training": False,
    "stage": "idle",
    "message": "Ready to start training.",
    "download_progress": 0,
    "downloaded_images": 0,
    "valid_images": 0,
    "num_classes": 0,
    "current_epoch": 0,
    "total_epochs": 0,
    "train_accuracy": None,
    "val_accuracy": None,
    "train_loss": None,
    "val_loss": None,
    "started_at": None,
    "updated_at": None,
    "completed_at": None,
    "error": None,
}


class TrainingStatusManager:
    """Manages live training progress and prevents concurrent runs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        if not TRAINING_STATUS_PATH.exists():
            write_json(TRAINING_STATUS_PATH, dict(DEFAULT_STATUS))

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            data = read_json(TRAINING_STATUS_PATH, dict(DEFAULT_STATUS))
            return {**DEFAULT_STATUS, **data}

    def update(self, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            current = read_json(TRAINING_STATUS_PATH, dict(DEFAULT_STATUS))
            current.update(kwargs)
            current["updated_at"] = _utc_now()
            write_json(TRAINING_STATUS_PATH, current)
            return current

    def reset_for_new_run(self) -> Dict[str, Any]:
        with self._lock:
            fresh = dict(DEFAULT_STATUS)
            fresh["is_training"] = True
            fresh["stage"] = "initializing"
            fresh["message"] = "Initializing dataset discovery and training pipeline..."
            fresh["started_at"] = _utc_now()
            fresh["updated_at"] = _utc_now()
            write_json(TRAINING_STATUS_PATH, fresh)
            return fresh


training_status_manager = TrainingStatusManager()
