# Vercel Deployment Guide — EcoSort AI Backend

This guide explains how to deploy the **EcoSort AI Flask Backend** (`api/index.py` + `backend/`) as a separate Vercel project and connect your already-deployed Vercel frontend to it.

---

## 1. Push Updated Code to GitHub

```bash
git status
git add .
git commit -m "Prepare EcoSort AI backend for Vercel serverless deployment"
git push origin main
```

*(Ensure `backend/model/waste_classifier.keras`, `class_names.json`, `model_metadata.json`, `ood_centroids.json`, and `backend/data/reports/*` are committed. `.gitignore` and `.vercelignore` automatically exclude `backend/data/datasets/`.)*

---

## 2. Import the Repository into Vercel (Backend Project)

1. Open [Vercel Dashboard](https://vercel.com/dashboard) → **Add New… → Project**.
2. Import your GitHub repository.
3. **Root Directory:** Leave as repository root (`.`).  
   *(Important: `api/index.py` and `vercel.json` live at the repository root so `from backend.app import app` resolves `backend/` and `backend/model/` cleanly.)*
4. **Framework Preset:** `Other`.
5. **Install Command (Override):**
   ```bash
   pip install -r backend/requirements.txt
   ```
   *(Using `backend/requirements.txt` installs only the 5 runtime inference packages: `flask`, `flask-cors`, `tensorflow`, `numpy`, `pillow`, excluding heavy training/dev packages.)*

---

## 3. Python 3.12 Runtime & Dependency Resolution

Vercel's current Python runtime supports **3.12 (default), 3.13, and 3.14** (Python 3.11 is no longer supported).

This repository configures Python 3.12 and production-only dependencies via:
- `.python-version`: `3.12`
- `pyproject.toml`: Pins `requires-python = ">=3.12,<3.13"`, sets `[tool.vercel] entrypoint = "api.index:app"`, and lists **only** the 5 runtime inference dependencies (`flask==3.0.0`, `flask-cors==4.0.0`, `tensorflow==2.16.1`, `numpy==1.26.4`, `pillow==10.4.0`).
- Because `pyproject.toml` is present without a `uv.lock`, Vercel's `uv` build pipeline prioritizes `pyproject.toml` and does **not** install the full training dependencies from root `requirements.txt`.
- `backend/requirements.txt` mirrors the exact same 5 runtime dependencies if you set a custom install command (`pip install -r backend/requirements.txt`).

---

## 4. Environment Variables on Vercel

In your Vercel Backend Project → **Settings → Environment Variables**, add:

| Variable | Value | Purpose |
| :--- | :--- | :--- |
| `ECOSORT_ALLOWED_ORIGINS` | `https://your-frontend-app.vercel.app` | Restricts CORS to your deployed frontend URL (comma-separated for multiple origins). |
| `ECOSORT_MAX_UPLOAD_MB` | `4` | Keeps upload validation below Vercel's 4.5 MB request body limit (default is `4` in serverless). |
| `ECOSORT_DEBUG` | `false` | Ensures Flask debug mode is disabled in production. |

---

## 5. Deploy & Obtain Backend URL

1. Click **Deploy** in Vercel.
2. Once the build finishes, copy your backend deployment URL, for example:
   `https://your-ecosort-backend.vercel.app`

---

## 6. Connect Your Separate Frontend to the Backend

1. Open `frontend/js/config.js` in your frontend project.
2. Set `API_BASE_URL` to your real Vercel backend URL (no trailing slash):
   ```js
   window.ECOSORT_CONFIG = {
     API_BASE_URL: "https://your-ecosort-backend.vercel.app",
   };
   ```
3. Commit and push/redeploy your frontend on Vercel.
4. For local development, keep `API_BASE_URL: ""`.

---

## 7. Verify the Deployed Backend

Test `/api/health`:
```bash
curl https://your-ecosort-backend.vercel.app/api/health
```
Expected JSON:
```json
{
  "model_available": true,
  "model_loaded": false,
  "service": "EcoSort AI Backend",
  "status": "ok"
}
```
*(In serverless mode, `model_loaded` starts `false` for fast cold starts and becomes `true` on the first `/api/predict` request.)*

---

## 8. Troubleshooting Vercel Limitations (Important!)

1. **Function Bundle Size Limit (Hard Blocker on Vercel Standard Python Functions):**
   - Verified PyPI Linux `cp312` (`x86_64`) wheel sizes:
     - `tensorflow==2.16.1`: **562.62 MB** compressed (~1.5+ GB uncompressed)
     - `tensorflow-cpu==2.16.1`: **204.25 MB** compressed (~600+ MB uncompressed)
     - `numpy==1.26.4`: **17.12 MB** compressed
     - `pillow==10.4.0`: **4.25 MB** compressed
     - `flask` + `flask-cors`: **0.11 MB** compressed
     - `backend/model/` (`waste_classifier.keras` + JSONs): **21.02 MB**
   - Because Vercel Python Functions are backed by AWS Lambda (250 MB unzipped / 50 MB zipped bundle limit), **both `tensorflow` and `tensorflow-cpu` exceed Vercel's 250 MB unzipped limit**.
   - **Recommended Production Path:** If Vercel rejects the build with `FUNCTION_SIZE_LIMIT_EXCEEDED`, deploy the exact same `backend/app.py` (with `gunicorn`) on a container-friendly Python host such as **Render**, **Railway**, or **Google Cloud Run**, and point `frontend/js/config.js` (`API_BASE_URL`) to that backend URL.
2. **Memory & Cold Start Timeout:**
   - Loading `MobileNetV2` + `waste_classifier.keras` (20.8 MB) requires ~600–900 MB RAM and several seconds on cold start. Ensure your serverless plan allows sufficient memory/timeout (e.g., 1024+ MB, 30s+).
3. **Request Body Size Limit (4.5 MB):**
   - Vercel enforces a strict 4.5 MB request payload limit. `frontend/js/app.js` transparently compresses images larger than 3.5 MB before upload, and `backend/config.py` defaults `MAX_UPLOAD_BYTES` to 4 MB in serverless mode.
