# EcoSort AI — Model Evaluation Report

## Model Configuration

- **Architecture:** MobileNetV2 (ImageNet pretrained base + GlobalAveragePooling2D + Dropout(0.3) + Dense(7, softmax))
- **Input Size:** 224 × 224 × 3 RGB
- **Training Strategy:** 12 epochs frozen-base transfer learning (`lr=1e-3`) + 8 epochs fine-tuning of top 30 layers (`lr=1e-4`, BatchNorm frozen) with balanced class weights, EarlyStopping, and ReduceLROnPlateau.
- **Test Split:** 469 independent held-out images (15% stratified split, MD5-deduplicated).

## Overall Test Metrics

| Metric | Score |
| :--- | :---: |
| **Test Accuracy** | **86.14%** |
| **Weighted Precision** | **87.81%** |
| **Weighted Recall** | **86.14%** |
| **Weighted F1-Score** | **85.33%** |
| **Macro Precision** | 88.90% |
| **Macro Recall** | 80.02% |
| **Macro F1-Score** | 80.97% |

## Per-Class Performance

| Category | Precision | Recall | F1-Score | Test Support |
| :--- | :---: | :---: | :---: | :---: |
| Cardboard | 94.7% | 88.5% | 91.5% | 61 |
| General Trash | 100.0% | 30.0% | 46.2% | 20 |
| Glass | 81.8% | 94.7% | 87.8% | 76 |
| Metal | 74.7% | 96.7% | 84.3% | 61 |
| Organic | 97.7% | 95.6% | 96.6% | 90 |
| Paper | 79.6% | 92.1% | 85.4% | 89 |
| Plastic | 93.8% | 62.5% | 75.0% | 72 |

## Artifacts

- Saved Keras model: `backend/model/waste_classifier.keras`
- Class names: `backend/model/class_names.json`
- Full metadata & history: `backend/model/model_metadata.json`
- Confusion matrix plot: `backend/data/reports/confusion_matrix.png`
- Training curves plot: `backend/data/reports/training_history.png`
