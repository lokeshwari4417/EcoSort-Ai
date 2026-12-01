# API Test Report — EcoSort AI

**Status:** **PASS** (12/12 `pytest` tests + live HTTP `200` asset verification)

| Endpoint | Method | Verified Behavior | Status |
| :--- | :--- | :--- | :---: |
| `/api/health` | `GET` | Returns `status: "ok"`, `model_loaded: true` | **PASS** |
| `/api/model/status` | `GET` | Returns model status without exposing local paths | **PASS** |
| `/api/model/classes` | `GET` | Returns 7 canonical waste classes | **PASS** |
| `/api/model/metrics` | `GET` | Returns real evaluation metrics, history, and chart URLs | **PASS** |
| `/api/predict` | `POST` | Classifies valid images; rejects invalid/blank/oversized (`400`/`413`) and OOD noise (`is_unknown: true`) | **PASS** |
| `/api/train` | `POST` | Concurrency guard returns `409 Conflict` when training is active | **PASS** |
| `/api/train/status` | `GET` | Returns live JSON training progress | **PASS** |
| `/api/disposal-guide` | `GET` | Returns all 7 category guides or `404` on unknown category | **PASS** |
| `/api/analytics/categories` | `GET` | Returns dataset counts and per-class F1 scores | **PASS** |
| `/api/reports/<filename>` | `GET` | Serves `confusion_matrix.png` & `training_history.png`; blocks traversal (`404`) | **PASS** |
