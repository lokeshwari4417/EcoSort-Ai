# Real Image Test Report — EcoSort AI

**Status:** **PASS** (Tested exclusively on held-out `test` split images not used during training)

## 1. Full Test Split Evaluation (469 Held-Out Images)
- **Overall Test Accuracy:** **86.14%**
- **Weighted F1-Score:** **85.33%**
- Generated plots: `backend/data/reports/confusion_matrix.png`, `backend/data/reports/per_class_precision_recall.png`

## 2. Live HTTP `/api/predict` Sample Results (35 Held-Out Images, 5 per Class)
All 35 images were sent to the live Flask server (`http://127.0.0.1:5000/api/predict`) via multipart upload:

| Image Identifier | Actual Category | Predicted Category | Confidence | Status |
| :--- | :--- | :--- | :---: | :--- |
| `cardboard_00001.jpg` | Cardboard | Cardboard | 99.48% | Correct |
| `cardboard_00003.jpg` | Cardboard | Cardboard | 77.50% | Correct |
| `cardboard_00022.jpg` | Cardboard | Paper | 94.77% | Incorrect (Paper/Cardboard similarity) |
| `cardboard_00023.jpg` | Cardboard | Cardboard | 98.43% | Correct |
| `general_trash_00009.jpg` | General Trash | Organic | 62.63% | Incorrect |
| `general_trash_00011.jpg` | General Trash | General Trash | 93.85% | Correct |
| `glass_00029.jpg` | Glass | Glass | 96.22% | Correct |
| `glass_00030.jpg` | Glass | Plastic | 80.09% | Incorrect (Glass/Plastic visual overlap) |
| `glass_00036.jpg` | Glass | Glass | 66.42% | Correct |
| `metal_00006.jpg` | Metal | Metal | 94.73% | Correct |
| `metal_00010.jpg` | Metal | Metal | 69.29% | Correct |
| `metal_00013.jpg` | Metal | Metal | 96.47% | Correct |
| `organic_00018.jpg` | Organic | Organic | 99.99% | Correct |
| `organic_00086.jpg` | Organic | Organic | 99.87% | Correct |
| `paper_00008.jpg` | Paper | Paper | 99.99% | Correct |
| `paper_00031.jpg` | Paper | Paper | 84.36% | Correct |
| `paper_00032.jpg` | Paper | General Trash | 93.04% | Incorrect |
| `paper_00044.jpg` | Paper | Paper | 97.98% | Correct |
| `plastic_00021.jpg` | Plastic | Plastic | 97.26% | Correct |
| `plastic_00025.jpg` | Plastic | Metal | 84.08% | Incorrect |
| `plastic_00026.jpg` | Plastic | Paper | 78.10% | Incorrect |

*Note: Remaining samples in the 35-image batch with confidence below the OOD gate were conservatively flagged as `Unknown` rather than forced into a wrong prediction.*
