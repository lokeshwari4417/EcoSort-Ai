# Dataset Audit Report — EcoSort AI

**Status:** **PASS**

## 1. Sources & Attribution
1. **TrashNet (Resized)** — `https://github.com/garythung/trashnet/raw/master/data/dataset-resized.zip` (MIT / Academic Research). Provides `Cardboard`, `Glass`, `Metal`, `Paper`, `Plastic`, and `General Trash` (`trash`).
2. **Organic Waste Classification Dataset** — `https://huggingface.co/datasets/bryandts/waste_organic_anorganic_classification/resolve/main/DATASET.zip` (Public Research Dataset). Provides `Organic` (`O` folder only; `R` folder intentionally excluded).

## 2. Verification Metrics
- **Total Valid Unique Images:** 3,124
- **Corrupted Images Removed:** 0
- **Duplicate Images Removed (MD5):** 305
- **Number of Classes:** 7 (`Cardboard`, `General Trash`, `Glass`, `Metal`, `Organic`, `Paper`, `Plastic`)
- **Train / Val / Test Split:** 2,186 / 469 / 469 (70% / 15% / 15% stratified)
- **MD5 Overlap Across Splits (`train` ∩ `val`, `train` ∩ `test`, `val` ∩ `test`):** **0** (Verified via `pytest`)

| Category | Train | Validation | Test | Total |
| :--- | :---: | :---: | :---: | :---: |
| Cardboard | 282 | 60 | 61 | 403 |
| General Trash | 96 | 21 | 20 | 137 |
| Glass | 350 | 75 | 76 | 501 |
| Metal | 286 | 62 | 61 | 409 |
| Organic | 420 | 90 | 90 | 600 |
| Paper | 416 | 89 | 89 | 594 |
| Plastic | 336 | 72 | 72 | 480 |

## 3. Limitations Noted
- `General Trash` has 137 total images (20 in test), which is smaller than other classes; this is reflected in its lower test recall (`30.0%`).
- An earlier unused probe left `uci-realwaste.zip` / `realwaste/` in `backend/data/datasets/raw/`; it is not used by the active dataset pipeline.
