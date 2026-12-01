# End-to-End Test Report — EcoSort AI

**Test Date:** 2026-12-01  
**Live Server URL:** `http://127.0.0.1:5000`

| Workflow Step | Verification Method | Status | Notes |
| :--- | :--- | :---: | :--- |
| Backend startup & `/api/health` | Live HTTP `GET /api/health` | **PASS** | `model_loaded: true`, `status: "ok"` |
| Frontend static assets (`/`, CSS, JS) | Live HTTP `GET` | **PASS** | All 6 assets returned `200 OK` |
| Image upload & real inference (`/api/predict`) | Live HTTP `POST` across 35 held-out test images | **PASS** | Real MobileNetV2 inference + disposal guide returned |
| Unknown / OOD rejection (`/api/predict`) | Live HTTP `POST` with synthetic OOD & invalid files | **PASS** | OOD rejected (`is_unknown: true`); invalid/blank rejected (`400`) |
| Disposal Guide (`/api/disposal-guide`) | `pytest` + Live HTTP `GET` | **PASS** | All 7 categories returned accurately |
| Model Metrics (`/api/model/metrics`) | `pytest` + Live HTTP `GET` | **PASS** | Real test accuracy `86.14%`, confusion matrix & curves |
| Training concurrency guard (`POST /api/train`) | `pytest` (`409 Conflict` when active) | **PASS** | Prevents simultaneous training runs |
| Browser DOM click / LocalStorage UI flow | Automated Chrome DevTools | **BLOCKED** | Chrome `DevToolsActivePort` not enabled on host |
