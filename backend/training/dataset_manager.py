"""Dataset discovery, label mapping, validation, deduplication, and splitting."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import random
import shutil
from typing import Callable, Dict, List, Optional, Tuple
from PIL import Image, UnidentifiedImageError
from sklearn.model_selection import train_test_split

from backend.config import (
    DATASET_REPORT_PATH,
    PREPARED_DATASET_DIR,
    RANDOM_SEED,
    TARGET_CLASSES,
    TEST_SPLIT,
    TRAIN_SPLIT,
    VAL_SPLIT,
)
from backend.training.download_dataset import download_and_extract_datasets
from backend.utils.helpers import file_md5, get_logger, write_json

logger = get_logger(__name__)

VALID_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

# Careful semantic label mapping across TrashNet and UCI RealWaste
LABEL_MAPPING: Dict[str, str] = {
    "cardboard": "Cardboard",
    "paper": "Paper",
    "plastic": "Plastic",
    "metal": "Metal",
    "glass": "Glass",
    "food organics": "Organic",
    "vegetation": "Organic",
    "organic": "Organic",
    "organics": "Organic",
    "o": "Organic",
    "biological": "Organic",
    "compost": "Organic",
    "trash": "General Trash",
    "miscellaneous trash": "General Trash",
    "textile trash": "General Trash",
    "general trash": "General Trash",
    "other": "General Trash",
}


def _map_folder_to_target_class(folder_name: str) -> Optional[str]:
    normalized = folder_name.strip().lower().replace("_", " ").replace("-", " ")
    return LABEL_MAPPING.get(normalized)


def _is_valid_image(img_path: Path) -> bool:
    """Verify image integrity and minimum resolution."""
    try:
        with Image.open(img_path) as img:
            img.verify()
        with Image.open(img_path) as img:
            rgb = img.convert("RGB")
            w, h = rgb.size
            if w < 32 or h < 32:
                return False
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        return False


def prepare_datasets(
    progress_callback: Optional[Callable[[str, str, Dict], None]] = None,
    force_resplit: bool = False,
) -> Dict:
    """Run full automatic dataset preparation and return the dataset report."""
    if (
        not force_resplit
        and DATASET_REPORT_PATH.exists()
        and (PREPARED_DATASET_DIR / "train").exists()
        and (PREPARED_DATASET_DIR / "val").exists()
        and (PREPARED_DATASET_DIR / "test").exists()
    ):
        # Quick check that all target classes exist in prepared train dir
        if all((PREPARED_DATASET_DIR / "train" / cls).exists() for cls in TARGET_CLASSES):
            from backend.utils.helpers import read_json

            existing_report = read_json(DATASET_REPORT_PATH)
            if existing_report and existing_report.get("total_valid_images", 0) > 0:
                logger.info("Using existing prepared dataset split.")
                return existing_report

    def _notify(stage: str, msg: str, extra: Optional[Dict] = None) -> None:
        if progress_callback:
            progress_callback(stage, msg, extra or {})

    _notify("downloading_datasets", "Discovering and downloading public waste datasets...")

    def _dl_cb(pct: int, msg: str) -> None:
        _notify("downloading_datasets", msg, {"download_progress": pct})

    downloaded_sources = download_and_extract_datasets(progress_callback=_dl_cb)

    _notify("validating_images", "Scanning folders, validating images, and deduplicating...")

    seen_hashes = set()
    corrupted_count = 0
    duplicate_count = 0
    unmapped_folders = Counter()
    total_scanned = 0
    class_samples: Dict[str, List[Tuple[Path, str]]] = defaultdict(list)

    for src in downloaded_sources:
        extract_dir = Path(src["extract_dir"])
        src_id = src["id"]
        for path in extract_dir.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in VALID_IMAGE_SUFFIXES:
                continue
            # Ignore macOS metadata artifacts
            if "__MACOSX" in path.parts or path.name.startswith("._"):
                continue

            total_scanned += 1
            parent_label = path.parent.name
            target_class = _map_folder_to_target_class(parent_label)
            if target_class is None or target_class not in TARGET_CLASSES:
                unmapped_folders[parent_label] += 1
                continue

            if not _is_valid_image(path):
                corrupted_count += 1
                continue

            img_hash = file_md5(path)
            if img_hash in seen_hashes:
                duplicate_count += 1
                continue
            seen_hashes.add(img_hash)

            class_samples[target_class].append((path, src_id))

    # Validate class coverage and cap oversized classes deterministically
    missing_classes = [c for c in TARGET_CLASSES if len(class_samples[c]) < 50]
    if missing_classes:
        raise RuntimeError(
            f"Insufficient labeled samples for categories: {missing_classes}. "
            "Cannot train an incomplete classifier."
        )

    max_per_class = 600
    rng = random.Random(RANDOM_SEED)
    for cls in TARGET_CLASSES:
        if len(class_samples[cls]) > max_per_class:
            class_samples[cls] = rng.sample(class_samples[cls], max_per_class)

    _notify(
        "splitting_dataset",
        "Creating stratified 70/15/15 train/validation/test splits...",
        {"downloaded_images": total_scanned},
    )

    # Clean previous prepared directory
    if PREPARED_DATASET_DIR.exists():
        shutil.rmtree(PREPARED_DATASET_DIR)

    all_paths: List[Path] = []
    all_labels: List[str] = []
    for cls in TARGET_CLASSES:
        for img_path, _ in class_samples[cls]:
            all_paths.append(img_path)
            all_labels.append(cls)

    train_paths, temp_paths, train_labels, temp_labels = train_test_split(
        all_paths,
        all_labels,
        train_size=TRAIN_SPLIT,
        stratify=all_labels,
        random_state=RANDOM_SEED,
    )

    val_ratio_of_temp = VAL_SPLIT / (VAL_SPLIT + TEST_SPLIT)
    val_paths, test_paths, val_labels, test_labels = train_test_split(
        temp_paths,
        temp_labels,
        train_size=val_ratio_of_temp,
        stratify=temp_labels,
        random_state=RANDOM_SEED,
    )

    split_map = {
        "train": (train_paths, train_labels),
        "val": (val_paths, val_labels),
        "test": (test_paths, test_labels),
    }

    split_counts: Dict[str, Dict[str, int]] = {}
    for split_name, (paths, labels) in split_map.items():
        split_counts[split_name] = {c: 0 for c in TARGET_CLASSES}
        for idx, (src_path, label) in enumerate(zip(paths, labels)):
            dest_dir = PREPARED_DATASET_DIR / split_name / label
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_file = dest_dir / f"{label.lower().replace(' ', '_')}_{idx:05d}{src_path.suffix.lower()}"
            shutil.copy2(src_path, dest_file)
            split_counts[split_name][label] += 1

    total_valid = len(all_paths)
    per_class_total = {c: len(class_samples[c]) for c in TARGET_CLASSES}

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sources": [
            {
                "id": s["id"],
                "name": s["name"],
                "license": s["license"],
                "source_page": s["source_page"],
                "resolved_url": s["resolved_url"],
            }
            for s in downloaded_sources
        ],
        "target_classes": TARGET_CLASSES,
        "total_scanned_images": total_scanned,
        "corrupted_removed": corrupted_count,
        "duplicates_removed": duplicate_count,
        "total_valid_images": total_valid,
        "per_class_totals": per_class_total,
        "split_ratios": {
            "train": TRAIN_SPLIT,
            "val": VAL_SPLIT,
            "test": TEST_SPLIT,
        },
        "split_counts": split_counts,
        "unmapped_folders": dict(unmapped_folders),
    }

    write_json(DATASET_REPORT_PATH, report)
    _notify(
        "dataset_ready",
        f"Prepared {total_valid} valid images across {len(TARGET_CLASSES)} categories.",
        {
            "downloaded_images": total_scanned,
            "valid_images": total_valid,
            "num_classes": len(TARGET_CLASSES),
        },
    )
    logger.info("Dataset preparation complete: %d valid images.", total_valid)
    return report
