# Performance Report — EcoSort AI

**Status:** **PASS**

## 1. Test Environment Specifications
- **OS:** Microsoft Windows 11 Home Single Language (Build 26300)
- **RAM:** 16,088 MB (~16 GB)
- **Compute:** CPU-only execution (TensorFlow 2.16.1 with AVX2 / AVX_VNNI / FMA; no NVIDIA GPU)
- **Python:** 3.11.9

## 2. Measured Live API Prediction Latency (35 Sequential Requests to `/api/predict`)
- **Min Latency:** `148.5 ms`
- **Mean Latency:** `237.2 ms`
- **95th Percentile (p95):** `327.7 ms`
- **Max Latency:** `382.9 ms`

## 3. Memory & Resource Efficiency
- **Singleton Model Loading:** `WastePredictionService` loads `waste_classifier.keras` once at startup and reuses the in-memory graph across all requests (no per-request model reloading).
- **Zero Disk Accumulation:** Uploaded images are decoded from `BytesIO` in memory; `backend/data/uploads/` remains empty (`0` files).
- **LocalStorage Footprint:** `frontend/js/storage.js` compresses thumbnails to `<= 140px` JPEG (`0.72` quality) and caps history at 200 items.
