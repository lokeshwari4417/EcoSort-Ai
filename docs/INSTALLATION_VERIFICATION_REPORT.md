# Installation Verification Report — EcoSort AI

**Status:** **PASS** (Verified paths, `requirements.txt`, and missing-model behavior)

## 1. Dependency & Path Audit
- **Python Dependencies:** Pinned in `requirements.txt` and `backend/requirements.txt` (`flask==3.0.0`, `flask-cors==4.0.0`, `tensorflow==2.16.1`, `numpy==1.26.4`, `opencv-python-headless==4.10.0.84`, `pillow==10.4.0`, `scikit-learn==1.5.2`, `matplotlib==3.8.4`, `requests==2.34.2`).
- **Node Dependencies:** None required (Chart.js 4.4.4 loaded via CDN in `frontend/index.html`).
- **Environment-Independent Paths:** All paths in `backend/config.py` use `Path(__file__).resolve().parent` with zero hardcoded machine-specific paths.
- **Git Exclusions:** `.gitignore` excludes `backend/data/datasets/` and `backend/data/uploads/` so the repository stays lightweight while preserving trained model weights (`backend/model/waste_classifier.keras`) and reports.
- **Missing Model Behavior:** If `waste_classifier.keras` is absent, `/api/health` and `/api/model/status` report `model_available: false`, and `/api/predict` returns HTTP `503` with *"No trained model is available yet. Please run model training first."*
