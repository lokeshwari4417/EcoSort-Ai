# Model Evaluation Report — EcoSort AI

**Status:** **PASS**

## 1. Model Verification
- **Model File:** `backend/model/waste_classifier.keras`
- **Architecture:** `MobileNetV2` (ImageNet weights) + `Rescaling(1/127.5, offset=-1.0)` + `GlobalAveragePooling2D` + `Dropout(0.3)` + `Dense(7, softmax)`
- **Input Shape:** `(None, 224, 224, 3)` | **Output Shape:** `(None, 7)`
- **Class Alignment:** Verified against `backend/model/class_names.json` (`['Cardboard', 'General Trash', 'Glass', 'Metal', 'Organic', 'Paper', 'Plastic']`).

## 2. Actual Test-Set Metrics (469 Held-Out Images)
- **Test Accuracy:** **86.14%**
- **Weighted Precision:** **87.81%**
- **Weighted Recall:** **86.14%**
- **Weighted F1-Score:** **85.33%**
- **Macro Precision / Recall / F1:** 88.90% / 80.02% / 80.97%

| Category | Precision | Recall | F1-Score | Support |
| :--- | :---: | :---: | :---: | :---: |
| Cardboard | 94.74% | 88.52% | 91.53% | 61 |
| General Trash | 100.00% | 30.00% | 46.15% | 20 |
| Glass | 81.82% | 94.74% | 87.80% | 76 |
| Metal | 74.68% | 96.72% | 84.29% | 61 |
| Organic | 97.73% | 95.56% | 96.63% | 90 |
| Paper | 79.61% | 92.13% | 85.42% | 89 |
| Plastic | 93.75% | 62.50% | 75.00% | 72 |

## 3. Edge-Case & OOD Prediction Verification
- All 7 categories tested via `/api/predict` with real test-split images (**PASS**).
- Blurry, very dark, and very bright image variants processed without errors (**PASS**).
- Blank white image (`128x128`), tiny image (`16x16`), corrupted bytes, and `.txt` file rejected with HTTP `400` (**PASS**).
- Random-noise OOD image rejected with `is_unknown: True` via cosine similarity gate (`0.47 < 0.52`) (**PASS**).
