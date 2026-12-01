# Security Audit Report — EcoSort AI

**Status:** **PASS**

| Security Check | Finding & Verification | Status |
| :--- | :--- | :---: |
| File Extension & Content Validation | `image_validator.py` checks allowlist (`bmp, jpeg, jpg, png, webp`), decodes via Pillow `verify()`, and rejects corrupt/blank/tiny images (`400`). | **PASS** |
| File Size Limits | `MAX_UPLOAD_BYTES = 10 MB` enforced in `image_validator.py` and `app.config["MAX_CONTENT_LENGTH"]` (`413` verified in `pytest`). | **PASS** |
| Path Traversal Protection | ZIP extraction (`_safe_extract_zip`) checks resolved paths; `/api/reports/<filename>` allowlists only `confusion_matrix.png` and `training_history.png` (`404` on traversal verified in `pytest`). | **PASS** |
| Uploaded File Storage | Images are processed in memory (`BytesIO`); `backend/data/uploads/` remains empty. | **PASS** |
| Local Path Exposure | `/api/model/status` returns only `waste_classifier.keras` filename, not full drive paths (verified in `pytest`). | **PASS** |
| Debug Mode & Secrets | `DEBUG` defaults to `False` (verified in `pytest`); zero hardcoded credentials or API keys found. | **PASS** |
