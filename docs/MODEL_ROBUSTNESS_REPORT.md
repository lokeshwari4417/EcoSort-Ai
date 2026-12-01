# Model Robustness Report — EcoSort AI

**Status:** **PASS** (with documented lighting/framing sensitivities)

## 1. Transformation Stress Tests (Held-Out `test` Images)
Tested held-out images from `Organic`, `Plastic`, `Glass`, and `Metal` across 7 image conditions:

| Condition | Observed Behavior |
| :--- | :--- |
| **Gaussian Blur (`radius=4`)** | `Organic` (99.36%) and `Metal` (74.14%) remained correct; `Plastic` shifted to `Cardboard`; `Glass` flagged `Unknown`. |
| **Low Resolution (`48x48` upscaled)** | `Organic` (99.98%) and `Metal` (58.51%) remained correct; `Plastic` and `Glass` flagged `Unknown`. |
| **Rotation (`90°`)** | `Metal` (95.48%) remained correct; others showed lower confidence and triggered conservative `Unknown` rejection. |
| **Extreme Dark (`0.3x`) / Bright (`2.2x`)** | Extreme lighting degraded confidence; most variants were safely rejected as `Unknown`. |
| **50% Center Crop** | `Organic` (84.4%) remained correct; `Glass` shifted to `Plastic` (expected due to loss of bottle silhouette). |

## 2. Mitigations Implemented
- **Non-blocking Input Quality Warnings:** `backend/services/image_validator.py` now computes `mean_brightness` and attaches actionable warnings (e.g., *"Image appears quite dark; brighter lighting may improve accuracy."*) returned in `/api/predict` and rendered in the UI.
- **Single-Object Scope:** EcoSort AI performs whole-image classification (not multi-object detection) and communicates this clearly in the Classification UI and About page.
