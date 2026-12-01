# Unknown & Non-Waste Image Test Report — EcoSort AI

**Status:** **PASS** (within documented OOD scope)

## 1. Multi-Signal Rejection Mechanism
EcoSort AI does **not** rely solely on raw softmax probability. Predictions are gated by four independent checks in `backend/services/prediction.py`:
1. Top-1 confidence `>= 0.50`
2. Top-1 minus Top-2 margin `>= 0.12`
3. Shannon entropy `<= 1.50`
4. Penultimate-layer (`global_avg_pool`) cosine similarity to predicted class centroid `>= 0.48`

## 2. Validation-Set Threshold Calibration (105 Validation Images)
Thresholds were calibrated on the **validation split** (15 images/class × 7 classes = 105 images), not the test split:
- **Before calibration** (`conf >= 0.58`, `sim >= 0.52`): Known-class False Rejection Rate (FRR) = **20.95%** (22/105).
- **After calibration** (`conf >= 0.50`, `sim >= 0.48`): Known-class False Rejection Rate (FRR) = **9.52%** (10/105); Known-class correct = 70/105.

## 3. Synthetic OOD & Invalid Input Test Results
| Test Input | Result | Confidence | Rejected? | Status |
| :--- | :--- | :---: | :---: | :---: |
| Random Gaussian/Uniform Noise (`224x224`) | `Unknown` (cos sim `0.45 < 0.48`) | 90.34% | Yes | **PASS** |
| Color Checkerboard (`224x224`) | `Unknown` (cos sim `0.30 < 0.48`) | 93.39% | Yes | **PASS** |
| Smooth RGB Gradient (`224x224`) | `Unknown` (low conf + high entropy + cos sim `0.31`) | 41.05% | Yes | **PASS** |
| Blank White Image (`128x128`) | Rejected by `image_validator.py` (`400`) | — | Yes | **PASS** |
| Tiny Image (`16x16`), `.txt`, Corrupt `.jpg` | Rejected by `image_validator.py` (`400`) | — | Yes | **PASS** |
| Real-world non-waste photos (dogs, cats, cars, people) | **NOT TESTED** (no external OOD photo dataset bundled) | — | — | **NOT TESTED** |

## 4. Limitations
- Cosine-similarity OOD gating significantly reduces overconfident false positives on synthetic/out-of-domain textures, but no closed-set classifier can guarantee 100% rejection of every unseen real-world object (e.g., an aluminum-colored car bumper may still share visual features with `Metal`).
