# Demonstration Checklist — EcoSort AI

Use this step-by-step sequence during the live project demonstration:

- [ ] **1. Start Server:** Run `python scripts/run_project.py` and open `http://127.0.0.1:5000`.
- [ ] **2. Home Page:** Show the light-theme SaaS UI, 7 supported material streams, and the green `MobileNetV2 Model Ready` status pill.
- [ ] **3. Architecture & Dataset:** Briefly open **About** (`#about`) to explain the database-free architecture, TrashNet + Hugging Face Organic dataset, and privacy model.
- [ ] **4. Model Evaluation:** Open **Model Info** (`#model-info`) to show the real `86.14%` test accuracy, `0.8533` weighted F1, per-class table, training curves, and confusion matrix.
- [ ] **5. Training Admin:** Open **Model Training** (`#training`) to show the live stage/epoch/accuracy tracker and `"Start AI Model Training"` button (explain background threading + `409` concurrency guard).
- [ ] **6. Real Waste Classification:** Open **Classify Waste** (`#classify`), drag-and-drop a real waste image (e.g., `Organic` or `Plastic`), click **Classify Waste**, and point out the confidence bar, alternative predictions, and smart disposal instructions.
- [ ] **7. Unknown Image Rejection:** Upload a non-waste/noisy or blank image to demonstrate safe rejection (`Unknown` message or `400` quality error) instead of a forced wrong guess.
- [ ] **8. LocalStorage Dashboard:** Open **Dashboard** (`#dashboard`), show updated counts, Chart.js doughnut/bar charts, delete a record, and refresh the page to prove persistence without a database.
- [ ] **9. Disposal Guide:** Open **Disposal Guide** (`#guide`) and test the `Compostable` / `Recyclable` filter pills and search bar.
- [ ] **10. Limitations & Future Scope:** Conclude by noting single-item framing, `General Trash` sample size, and future multi-object detection.
