# EcoSort AI — AI-Based Waste Classification & Smart Disposal System

EcoSort AI is a **database-free, locally executed** full-stack computer vision application that classifies waste images using a genuinely trained **MobileNetV2** deep learning model and provides practical disposal, recycling, and environmental impact recommendations.

## Key Features

- **Automatic Dataset Discovery & Preparation:** Automatically probes, downloads, extracts, validates, MD5-deduplicates, and splits public datasets (**TrashNet** + **Hugging Face Organic Waste**) into stratified 70/15/15 train/val/test sets.
- **Genuinely Trained MobileNetV2 Classifier:** Transfer learning + fine-tuning across 7 material categories (`Cardboard`, `General Trash`, `Glass`, `Metal`, `Organic`, `Paper`, `Plastic`), achieving **86.14% test accuracy** (`0.8533` weighted F1) on 469 held-out test images.
- **Unknown / Out-of-Distribution (OOD) Rejection:** Combines top-1 confidence (`>= 0.58`), top-2 margin (`>= 0.15`), and Shannon entropy (`<= 1.45`) plus image quality checks to reject non-waste, blank, or ambiguous uploads.
- **Smart Disposal Recommendation Engine:** Local dictionary-based guidance covering recyclability, preparation steps, disposal instructions, reuse ideas, and environmental impact.
- **Zero External Databases:** Prediction history and dashboard analytics (with Chart.js visualizations) are stored privately in browser `localStorage`. Uploaded images are processed in memory and never stored permanently.
- **Light-Theme SaaS Interface:** Responsive, accessible light-theme UI with Home, Classify (drag-and-drop + camera), Dashboard, Disposal Guide, Model Info, Training Admin, and About pages.

## System Architecture

```mermaid
flowchart LR
    User[Light-Theme Web UI] -->|Image Upload / Camera| API[Flask REST API]
    User <-->|History & Stats| LS[(Browser LocalStorage)]
    API --> Val[Image Validator]
    Val --> Inf[MobileNetV2 + OOD Gate]
    Inf -->|Known Waste| Guide[Disposal Recommendation Engine]
    Inf -->|Low Confidence| Reject[Unknown Image Rejection]
    Admin[Training Admin UI] -->|POST /api/train| Train[Background Trainer]
    Train --> DS[Auto Dataset Manager]
    DS --> Model[(model/waste_classifier.keras)]
```

## Project Structure

```text
EcoSort AI/
├── backend/
│   ├── app.py                  # Flask server & REST API
│   ├── config.py               # Environment-independent paths & thresholds
│   ├── model/                  # Saved Keras model, class_names.json, metadata
│   ├── training/               # Auto dataset download, prep, MobileNetV2 train & eval
│   ├── services/               # Image validator, prediction + OOD gate, disposal guide
│   ├── data/                   # Auto-downloaded datasets & evaluation reports
│   └── utils/                  # JSON, hashing, and logging helpers
├── frontend/
│   ├── index.html              # Multi-view SPA
│   ├── css/styles.css          # Light-theme design system
│   └── js/                     # API client, LocalStorage, Chart.js, UI controller
├── scripts/
│   ├── setup.py                # Dependency installer
│   ├── train_model.py          # CLI training runner
│   └── run_project.py          # Server launcher
├── docs/                       # Architecture, dataset info, model evaluation
├── requirements.txt
└── README.md
```

## Dataset Sources & Licenses

1. **TrashNet (Resized):** [garythung/trashnet](https://github.com/garythung/trashnet) — MIT / Academic Research (Cardboard, Glass, Metal, Paper, Plastic, Trash).
2. **Organic Waste Classification Dataset:** [bryandts/waste_organic_anorganic_classification](https://huggingface.co/datasets/bryandts/waste_organic_anorganic_classification) — Public Research Dataset (used exclusively for the `Organic` class).

## Installation & Startup

### 1. Install Dependencies
```bash
python scripts/setup.py
# or: pip install -r requirements.txt
```

### 2. Train the Model (Optional — already trained & saved)
```bash
python scripts/train_model.py
```
*(You can also trigger retraining anytime from the **Model Training** page in the web UI.)*

### 3. Start the Application
```bash
python scripts/run_project.py
```
Open **http://127.0.0.1:5000** in your browser.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Backend health and model load status |
| `GET` | `/api/model/status` | Model availability, classes, version, test accuracy |
| `GET` | `/api/model/classes` | Supported waste categories |
| `GET` | `/api/model/metrics` | Full evaluation metrics, history, and chart URLs |
| `POST` | `/api/predict` | Classify uploaded image (`multipart/form-data` `image`) |
| `POST` | `/api/train` | Start background dataset prep & model training |
| `GET` | `/api/train/status` | Poll live training stage, epoch, and accuracy/loss |
| `GET` | `/api/disposal-guide` | Get all or filtered disposal recommendations |
| `GET` | `/api/analytics/categories` | Dataset sample counts and per-class model F1 scores |

## Limitations & Future Enhancements

- Best accuracy is achieved with single-item photos on clean backgrounds; cluttered multi-object scenes may trigger Unknown rejection.
- Disposal recommendations provide general best practices; always verify specific municipal curbside rules.
- Future: Multi-object detection, barcode lookup, and localized municipal collection rules.
