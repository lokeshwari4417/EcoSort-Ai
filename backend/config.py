"""Application configuration for EcoSort AI."""
from pathlib import Path
import os

# Base directories (environment-independent)
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# Serverless environment detection (e.g., Vercel Python Functions)
IS_SERVERLESS = bool(
    os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
)

# Data & model paths
DATA_DIR = BACKEND_DIR / "data"
DATASETS_DIR = DATA_DIR / "datasets"
RAW_DATASETS_DIR = DATASETS_DIR / "raw"
PREPARED_DATASET_DIR = DATASETS_DIR / "prepared"
REPORTS_DIR = DATA_DIR / "reports"
UPLOAD_TEMP_DIR = Path("/tmp/ecosort_uploads") if IS_SERVERLESS else (DATA_DIR / "uploads")

MODEL_DIR = BACKEND_DIR / "model"
MODEL_PATH = MODEL_DIR / "waste_classifier.keras"
CLASS_NAMES_PATH = MODEL_DIR / "class_names.json"
MODEL_METADATA_PATH = MODEL_DIR / "model_metadata.json"
OOD_CENTROIDS_PATH = MODEL_DIR / "ood_centroids.json"
TRAINING_STATUS_PATH = REPORTS_DIR / "training_status.json"
DATASET_REPORT_PATH = REPORTS_DIR / "dataset_report.json"
EVALUATION_REPORT_PATH = REPORTS_DIR / "evaluation_report.json"

# Avoid creating project-directory folders at import time on read-only serverless filesystems
if not IS_SERVERLESS:
    for _dir in (
        RAW_DATASETS_DIR,
        PREPARED_DATASET_DIR,
        REPORTS_DIR,
        UPLOAD_TEMP_DIR,
        MODEL_DIR,
    ):
        _dir.mkdir(parents=True, exist_ok=True)

# Target waste categories (consistent canonical order)
TARGET_CLASSES = [
    "Cardboard",
    "General Trash",
    "Glass",
    "Metal",
    "Organic",
    "Paper",
    "Plastic",
]

# Image & training hyperparameters
IMAGE_SIZE = (224, 224)
BATCH_SIZE = int(os.environ.get("ECOSORT_BATCH_SIZE", "32"))
INITIAL_EPOCHS = int(os.environ.get("ECOSORT_INITIAL_EPOCHS", "12"))
FINETUNE_EPOCHS = int(os.environ.get("ECOSORT_FINETUNE_EPOCHS", "8"))
LEARNING_RATE = 1e-3
FINETUNE_LEARNING_RATE = 1e-4
TRAIN_SPLIT = 0.70
VAL_SPLIT = 0.15
TEST_SPLIT = 0.15
RANDOM_SEED = 42

# Upload & validation limits (respect Vercel 4.5 MB request body limit in serverless)
_default_upload_mb = "4" if IS_SERVERLESS else "10"
MAX_UPLOAD_BYTES = int(
    float(os.environ.get("ECOSORT_MAX_UPLOAD_MB", _default_upload_mb)) * 1024 * 1024
)
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "bmp"}

# CORS configuration
_raw_origins = os.environ.get("ECOSORT_ALLOWED_ORIGINS", "").strip()
if _raw_origins:
    ALLOWED_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]
elif IS_SERVERLESS:
    ALLOWED_ORIGINS = []  # Require explicit origin(s) via ECOSORT_ALLOWED_ORIGINS in production
else:
    ALLOWED_ORIGINS = ["*"]

# Unknown / Out-of-Distribution (OOD) rejection thresholds (calibrated on validation set)
CONFIDENCE_THRESHOLD = 0.50
MARGIN_THRESHOLD = 0.12
ENTROPY_THRESHOLD = 1.50  # Max Shannon entropy for 7 classes (ln(7) ~ 1.946)
FEATURE_SIMILARITY_THRESHOLD = 0.48  # Min cosine similarity to predicted class centroid

# Flask server config
HOST = os.environ.get("ECOSORT_HOST", "127.0.0.1")
PORT = int(os.environ.get("ECOSORT_PORT", "5000"))
DEBUG = os.environ.get("ECOSORT_DEBUG", "false").lower() == "true"
