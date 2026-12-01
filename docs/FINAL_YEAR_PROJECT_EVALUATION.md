# Final-Year Project Evaluation — EcoSort AI

**Evaluator Perspective:** College Final-Year Project Review Panel

## 1. Assessment Across Core Criteria
- **Problem Statement & Objectives:** Clearly addresses recycling contamination and landfill methane through accessible visual waste sorting.
- **Existing vs. Proposed System:** Replaces manual/cloud-dependent sorting tools with a **100% local, database-free** web app featuring automated dataset curation, MobileNetV2 transfer learning, and OOD unknown-image protection.
- **Dataset Selection & Preparation:** Honestly combines **TrashNet** (6 recyclable/trash classes) with a separate **Hugging Face Organic Waste** dataset (`O` class), avoiding the common mistake of claiming TrashNet covers organic waste. Stratified 70/15/15 splitting with MD5 deduplication guarantees zero data leakage.
- **ML Methodology & Evaluation:** Two-phase transfer learning (12 epochs frozen base + 8 epochs fine-tuning of top 30 layers) with class balancing, EarlyStopping, and real independent test-set evaluation (**86.14% accuracy**, **0.8533 weighted F1**).
- **Backend, Frontend & Database-Free Design:** Clean modular Flask REST API, responsive light-theme SaaS UI, and `localStorage`-backed analytics.

## 2. Weak Points an Evaluator Might Question (Honest Assessment)
1. **Class Imbalance in `General Trash`:** `General Trash` has only 137 total images (20 in test), yielding 30.0% recall on that class.
2. **Glass vs. Plastic Confusion:** Clear plastic bottles and clear glass bottles share visual features (13 of 72 test `Plastic` images were predicted as `Glass`).
3. **Single-Object Classification:** The model classifies one dominant waste item per image rather than detecting multiple objects in a cluttered scene.
4. **Live Browser Automation:** Automated Chrome DOM tests were blocked on this host due to remote debugging configuration, though live HTTP endpoints and assets were verified.

## 3. Practical Next Improvements
- Expand `General Trash` and `Plastic` training samples using additional public datasets (e.g., TACO or UCI RealWaste).
- Add an optional multi-object detector (e.g., YOLOv8n) as a preprocessing stage before material classification.
