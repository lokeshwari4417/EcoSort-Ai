"""Automatic dataset discovery, verification, download, and extraction."""
from pathlib import Path
from typing import Callable, Dict, List, Optional
import zipfile
import requests

from backend.config import RAW_DATASETS_DIR
from backend.utils.helpers import get_logger

logger = get_logger(__name__)

# Curated catalog of publicly accessible, credential-free waste datasets
PUBLIC_DATASET_CATALOG: List[Dict] = [
    {
        "id": "trashnet",
        "name": "TrashNet (Resized)",
        "description": (
            "Benchmark 6-class waste classification dataset (cardboard, glass, "
            "metal, paper, plastic, trash). Does not include organic waste."
        ),
        "license": "MIT / Academic Research",
        "source_page": "https://github.com/garythung/trashnet",
        "urls": [
            "https://github.com/garythung/trashnet/raw/master/data/dataset-resized.zip",
            "https://huggingface.co/datasets/garythung/trashnet/resolve/main/dataset-resized.zip",
        ],
        "archive_name": "trashnet-dataset-resized.zip",
        "covers_organic": False,
    },
    {
        "id": "organic_waste",
        "name": "Organic Waste Classification Dataset (HuggingFace)",
        "description": (
            "Publicly hosted waste dataset providing labeled Organic waste images "
            "to complement TrashNet's 6 recyclable/trash categories."
        ),
        "license": "Public Research Dataset (HuggingFace Hub)",
        "source_page": "https://huggingface.co/datasets/bryandts/waste_organic_anorganic_classification",
        "urls": [
            "https://huggingface.co/datasets/bryandts/waste_organic_anorganic_classification/resolve/main/DATASET.zip",
        ],
        "archive_name": "hf-organic-waste.zip",
        "covers_organic": True,
    },
]

_HTTP_HEADERS = {"User-Agent": "EcoSortAI-DatasetManager/1.0"}


def discover_available_datasets() -> List[Dict]:
    """Probe public dataset URLs to verify reachability without credentials."""
    available: List[Dict] = []
    for ds in PUBLIC_DATASET_CATALOG:
        working_url: Optional[str] = None
        content_length: Optional[int] = None
        for url in ds["urls"]:
            try:
                resp = requests.head(
                    url, allow_redirects=True, timeout=15, headers=_HTTP_HEADERS
                )
                if resp.status_code == 200:
                    working_url = url
                    cl = resp.headers.get("content-length")
                    content_length = int(cl) if cl and cl.isdigit() else None
                    break
            except requests.RequestException as exc:
                logger.warning("Probe failed for %s: %s", url, exc)
        if working_url:
            entry = dict(ds)
            entry["resolved_url"] = working_url
            entry["content_length"] = content_length
            available.append(entry)
        else:
            logger.error("No reachable public URL found for dataset '%s'.", ds["id"])
    return available


def _safe_extract_zip(zip_path: Path, extract_to: Path) -> None:
    """Extract a ZIP archive while preventing zip-slip path traversal."""
    extract_to.mkdir(parents=True, exist_ok=True)
    target_root = extract_to.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            member_path = (target_root / member.filename).resolve()
            if not str(member_path).startswith(str(target_root)):
                raise ValueError(f"Unsafe path in ZIP archive: {member.filename}")
        zf.extractall(target_root)


def download_and_extract_datasets(
    progress_callback: Optional[Callable[[int, str], None]] = None,
) -> List[Dict]:
    """Discover, download, and extract all required public datasets."""
    datasets = discover_available_datasets()
    if not datasets:
        raise RuntimeError(
            "Unable to reach any public waste classification dataset URLs. "
            "Please check internet connectivity and try again."
        )

    has_organic = any(d.get("covers_organic") for d in datasets)
    if not has_organic:
        raise RuntimeError(
            "No accessible organic waste dataset was found. TrashNet alone "
            "does not contain an Organic class; cannot train an Organic classifier."
        )

    downloaded_records: List[Dict] = []
    total = len(datasets)

    for idx, ds in enumerate(datasets):
        ds_id = ds["id"]
        archive_path = RAW_DATASETS_DIR / ds["archive_name"]
        extract_dir = RAW_DATASETS_DIR / ds_id

        if extract_dir.exists() and any(extract_dir.rglob("*.*")):
            logger.info("Dataset '%s' already extracted at %s.", ds_id, extract_dir)
            pct = int(((idx + 1) / total) * 100)
            if progress_callback:
                progress_callback(pct, f"Using cached {ds['name']} dataset.")
            downloaded_records.append({**ds, "extract_dir": str(extract_dir)})
            continue

        if not archive_path.exists():
            url = ds["resolved_url"]
            logger.info("Downloading %s from %s ...", ds["name"], url)
            if progress_callback:
                base_pct = int((idx / total) * 100)
                progress_callback(base_pct, f"Downloading {ds['name']}...")

            with requests.get(
                url, stream=True, timeout=(15, 30), headers=_HTTP_HEADERS
            ) as resp:
                resp.raise_for_status()
                total_bytes = int(resp.headers.get("content-length", 0) or 0)
                downloaded_bytes = 0
                tmp_archive = archive_path.with_suffix(".zip.part")
                with tmp_archive.open("wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
                            downloaded_bytes += len(chunk)
                            if total_bytes > 0 and progress_callback:
                                ds_frac = downloaded_bytes / total_bytes
                                overall = int(((idx + ds_frac * 0.85) / total) * 100)
                                progress_callback(
                                    overall,
                                    f"Downloading {ds['name']} ({downloaded_bytes // (1024 * 1024)} MB)...",
                                )
                tmp_archive.replace(archive_path)

        if progress_callback:
            progress_callback(
                int(((idx + 0.9) / total) * 100),
                f"Extracting {ds['name']}...",
            )
        logger.info("Extracting %s to %s ...", archive_path, extract_dir)
        _safe_extract_zip(archive_path, extract_dir)
        downloaded_records.append({**ds, "extract_dir": str(extract_dir)})

        if progress_callback:
            progress_callback(
                int(((idx + 1) / total) * 100),
                f"Prepared {ds['name']}.",
            )

    return downloaded_records
