# EcoSort AI — System Architecture

EcoSort AI is a **database-free, locally executed** AI waste classification and smart disposal recommendation web application.

## Architectural Principles

1. **Zero External Databases:** No SQL/NoSQL/cloud databases are used. User prediction history and analytics reside exclusively in browser `localStorage`, while datasets, model weights, and evaluation reports reside on the local filesystem.
2. **Privacy-Preserving Inference:** Uploaded user images are validated and processed in memory (`PIL.Image` via `BytesIO`) and are never permanently saved to disk.
3. **Automatic Dataset & Training Pipeline:** Public datasets are discovered, verified via HTTP, downloaded, extracted, MD5-deduplicated, and split into stratified 70/15/15 train/val/test sets automatically.
4. **Multi-Signal Unknown/OOD Rejection:** Predictions are gated by top-1 confidence threshold (`0.58`), top-1 vs. top-2 margin (`0.15`), and Shannon entropy (`1.45`) to reject non-waste or ambiguous images.

## System Diagram

```mermaid
flowchart LR
    User[Browser UI - Light Theme] -->|Upload / Camera| FlaskAPI[Flask REST API]
    User <-->|History & Stats| LocalStorage[(Browser LocalStorage)]
    FlaskAPI --> Validator[Image Validator]
    Validator --> Predictor[MobileNetV2 Inference + OOD Gate]
    Predictor -->|Known Waste| Guide[Local Disposal Recommendation Engine]
    Predictor -->|Low Confidence / Ambiguous| Unknown[Unknown Image Rejection]
    Admin[Training Admin UI] -->|POST /api/train| Trainer[Background Training Worker]
    Trainer --> DatasetMgr[Auto Dataset Manager]
    DatasetMgr -->|TrashNet + HF Organic| Prepared[(Prepared 70/15/15 Splits)]
    Trainer --> ModelFile[(model/waste_classifier.keras)]
    Trainer --> Reports[(data/reports/*.json & *.png)]
```
