"""Comprehensive pytest suite for EcoSort AI audit and verification."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import pytest
import tensorflow as tf

from backend.app import app
from backend.config import (
    CLASS_NAMES_PATH,
    DEBUG,
    MAX_UPLOAD_BYTES,
    MODEL_PATH,
    PREPARED_DATASET_DIR,
    PROJECT_ROOT,
    TARGET_CLASSES,
    UPLOAD_TEMP_DIR,
)
from backend.services.disposal_guide import (
    DISPOSAL_GUIDE_DATA,
    get_all_disposal_guides,
    get_disposal_guide_for_category,
)
from backend.services.image_validator import ImageValidationError, validate_uploaded_image
from backend.services.prediction import prediction_service


@pytest.fixture(scope="module")
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


# ---------------------------------------------------------------------------
# Phase 2: Database-Free Architecture
# ---------------------------------------------------------------------------
def test_no_database_dependencies():
    db_terms = [
        "supabase",
        "firebase",
        "mysql",
        "pymysql",
        "mongodb",
        "pymongo",
        "postgres",
        "psycopg",
        "prisma",
        "sqlite",
        "sqlalchemy",
    ]
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(
            part in {"datasets", "__pycache__", ".git", "tests", "docs", "venv", ".venv", "env"}
            for part in path.parts
        ):
            continue
        if path.suffix not in {".py", ".js", ".css", ".txt"}:
            continue
        content = path.read_text(encoding="utf-8", errors="ignore").lower()
        for term in db_terms:
            assert term not in content, f"Unexpected DB reference '{term}' in {path}"


# ---------------------------------------------------------------------------
# Phase 3: Dataset Integrity & Zero Leakage
# ---------------------------------------------------------------------------
def test_dataset_splits_and_zero_leakage():
    splits = {}
    for split_name in ("train", "val", "test"):
        hashes = set()
        total = 0
        for cls in TARGET_CLASSES:
            cls_dir = PREPARED_DATASET_DIR / split_name / cls
            assert cls_dir.is_dir(), f"Missing split folder {cls_dir}"
            files = [p for p in cls_dir.iterdir() if p.is_file()]
            assert len(files) >= 15, f"Insufficient samples in {cls_dir}: {len(files)}"
            for p in files:
                total += 1
                hashes.add(hashlib.md5(p.read_bytes()).hexdigest())
        splits[split_name] = (total, hashes)

    assert len(splits["train"][1] & splits["val"][1]) == 0, "Train/Val MD5 leakage detected"
    assert len(splits["train"][1] & splits["test"][1]) == 0, "Train/Test MD5 leakage detected"
    assert len(splits["val"][1] & splits["test"][1]) == 0, "Val/Test MD5 leakage detected"


# ---------------------------------------------------------------------------
# Phase 4 & 5: Model Verification & Predictions Across All 7 Categories
# ---------------------------------------------------------------------------
def test_model_architecture_and_class_alignment():
    assert MODEL_PATH.exists()
    model = tf.keras.models.load_model(MODEL_PATH)
    assert model.input_shape == (None, 224, 224, 3)
    assert model.output_shape == (None, len(TARGET_CLASSES))
    saved_classes = json.loads(CLASS_NAMES_PATH.read_text(encoding="utf-8"))
    assert saved_classes == TARGET_CLASSES


@pytest.mark.parametrize("category", TARGET_CLASSES)
def test_real_test_image_prediction_per_category(client, category):
    img_path = next((PREPARED_DATASET_DIR / "test" / category).iterdir())
    with img_path.open("rb") as f:
        resp = client.post(
            "/api/predict",
            data={"image": (f, img_path.name)},
            content_type="multipart/form-data",
        )
    assert resp.status_code == 200
    data = resp.get_json()
    assert "predicted_category" in data
    assert data["status"] in {"classified", "rejected_unknown"}
    if not data["is_unknown"]:
        assert data["status"] == "classified"
        assert 0.0 <= data["confidence"] <= 1.0
        assert isinstance(data["alternatives"], list)
        assert len(data["alternatives"]) == 3
        assert data["unverified_candidate"] is None
        assert data["disposal_guide"] is not None
        assert data["disposal_guide"]["category"] == data["predicted_category"]
    else:
        assert data["status"] == "rejected_unknown"
        assert data["confidence"] is None
        assert data["confidence_percent"] is None
        assert data["alternatives"] == []
        assert data["unverified_candidate"] is not None
        assert data["disposal_guide"] is None


def test_edge_cases_and_ood_rejection(client):
    # Unsupported format
    r = client.post(
        "/api/predict",
        data={"image": (BytesIO(b"plain text"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 400

    # Corrupted bytes
    r = client.post(
        "/api/predict",
        data={"image": (BytesIO(b"\xff\xd8\xff\xe0corrupt"), "bad.jpg")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 400

    # Extremely small image (16x16)
    tiny = BytesIO()
    Image.new("RGB", (16, 16), (90, 140, 200)).save(tiny, format="PNG")
    tiny.seek(0)
    r = client.post(
        "/api/predict",
        data={"image": (tiny, "tiny.png")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 400

    # Blank white image
    blank = BytesIO()
    Image.new("RGB", (128, 128), (255, 255, 255)).save(blank, format="PNG")
    blank.seek(0)
    r = client.post(
        "/api/predict",
        data={"image": (blank, "blank.png")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 400

    # Oversized payload (> 10 MB)
    with pytest.raises(ImageValidationError):
        validate_uploaded_image("huge.jpg", b"0" * (MAX_UPLOAD_BYTES + 1))

    # Synthetic non-waste noise (must be flagged as Unknown via OOD check)
    rng = np.random.default_rng(123)
    noise = Image.fromarray(rng.integers(0, 255, (224, 224, 3), dtype=np.uint8))
    nbuf = BytesIO()
    noise.save(nbuf, format="PNG")
    nbuf.seek(0)
    r = client.post(
        "/api/predict",
        data={"image": (nbuf, "noise.png")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 200
    ood_json = r.get_json()
    assert ood_json["is_unknown"] is True
    assert ood_json["status"] == "rejected_unknown"
    assert ood_json["confidence"] is None
    assert ood_json["confidence_percent"] is None
    assert ood_json["alternatives"] == []
    assert ood_json["unverified_candidate"] is not None

    # Multi-category collage test (2x2 Plastic, Paper, Metal, Organic)
    collage = Image.new("RGB", (224, 224))
    quads = ["Plastic", "Paper", "Metal", "Organic"]
    offsets = [(0, 0), (112, 0), (0, 112), (112, 112)]
    for qcls, (ox, oy) in zip(quads, offsets):
        qp = next((PREPARED_DATASET_DIR / "test" / qcls).iterdir())
        with Image.open(qp) as qim:
            collage.paste(qim.convert("RGB").resize((112, 112)), (ox, oy))
    cbuf = BytesIO()
    collage.save(cbuf, format="JPEG")
    cbuf.seek(0)
    rc = client.post(
        "/api/predict",
        data={"image": (cbuf, "collage.jpg")},
        content_type="multipart/form-data",
    )
    assert rc.status_code == 200
    c_json = rc.get_json()
    if c_json["is_unknown"]:
        assert c_json["status"] == "rejected_unknown"
        assert c_json["confidence"] is None
        assert c_json["alternatives"] == []
        assert c_json["unverified_candidate"] is not None

    # Blurry, dark, bright transformations execute cleanly without crashing
    sample_p = next((PREPARED_DATASET_DIR / "test" / "Plastic").iterdir())
    with Image.open(sample_p) as im:
        rgb = im.convert("RGB")
        for variant in (
            rgb.filter(ImageFilter.GaussianBlur(radius=8)),
            ImageEnhance.Brightness(rgb).enhance(0.1),
            ImageEnhance.Brightness(rgb).enhance(2.8),
        ):
            res = prediction_service.predict(variant)
            assert "predicted_category" in res


# ---------------------------------------------------------------------------
# Phase 6 & 10 & 11: API, Disposal Guide & Security Checks
# ---------------------------------------------------------------------------
def test_api_endpoints_and_security(client):
    assert client.get("/api/health").status_code == 200
    status_data = client.get("/api/model/status").get_json()
    assert status_data["model_loaded"] is True
    assert ":" not in status_data["model_path"]  # No local drive/filesystem paths exposed

    assert client.get("/api/model/classes").get_json()["num_classes"] == 7
    metrics = client.get("/api/model/metrics").get_json()
    assert metrics["available"] is True
    assert metrics["evaluation"]["test_accuracy"] > 0.70

    assert client.get("/api/analytics/categories").status_code == 200
    assert client.get("/api/reports/confusion_matrix.png").status_code == 200
    assert client.get("/api/reports/training_history.png").status_code == 200

    # Web-triggered training routes removed cleanly
    assert client.get("/api/train/status").status_code == 404
    assert client.post("/api/train", json={"force_resplit": False}).status_code == 404

    # Path traversal attempt blocked
    assert client.get("/api/reports/../../config.py").status_code == 404

    # Disposal guide accuracy checks
    guides = get_all_disposal_guides()
    assert len(guides) == 7
    assert get_disposal_guide_for_category("UnknownCategory") is None
    assert "conditionally" in DISPOSAL_GUIDE_DATA["Plastic"]["recyclability"].lower()
    assert "clean & dry" in DISPOSAL_GUIDE_DATA["Paper"]["recyclability"].lower()
    assert DISPOSAL_GUIDE_DATA["Organic"]["recyclable_status"] == "compostable"
    assert DISPOSAL_GUIDE_DATA["Metal"]["recyclable_status"] == "recyclable"

    # Debug disabled by default & no uploaded files stored
    assert DEBUG is False
    assert len(list(UPLOAD_TEMP_DIR.glob("*"))) == 0

    # Missing image field -> 400
    assert client.post("/api/predict").status_code == 400

    # Oversized Flask request -> 413
    oversized = client.post(
        "/api/predict",
        data={"image": (BytesIO(b"x" * (MAX_UPLOAD_BYTES + 100_000)), "big.jpg")},
        content_type="multipart/form-data",
    )
    assert oversized.status_code == 413
