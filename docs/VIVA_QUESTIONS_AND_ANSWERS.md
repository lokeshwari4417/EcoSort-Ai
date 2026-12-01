# Viva Questions & Answers — EcoSort AI (32 Questions)

1. **What is the core objective of EcoSort AI?**  
   To classify waste images into 7 material streams (`Cardboard`, `General Trash`, `Glass`, `Metal`, `Organic`, `Paper`, `Plastic`) using a locally trained deep learning model and provide actionable disposal and recycling instructions without any external database.

2. **Why did you use a Convolutional Neural Network (CNN) instead of traditional ML?**  
   CNNs automatically learn hierarchical spatial features (edges, textures, reflections, shapes) directly from raw pixels, outperforming hand-crafted color/texture features on complex real-world waste images.

3. **What is Transfer Learning and why use it here?**  
   Transfer learning reuses feature representations learned on ImageNet (1.4M+ images) and adapts them to our 3,124-image waste dataset, achieving high accuracy with faster convergence and less overfitting.

4. **Why did you choose MobileNetV2?**  
   MobileNetV2 uses depthwise separable convolutions and inverted residual blocks with linear bottlenecks, making it lightweight (~9.4 MB base weights) and fast for CPU inference (~237 ms mean latency).

5. **How are images preprocessed before entering MobileNetV2?**  
   Images are converted to RGB, resized to `224×224`, and rescaled from `[0, 255]` to `[-1, 1]` via `Rescaling(scale=1/127.5, offset=-1.0)` inside the model.

6. **Why did you put the Rescaling layer inside the Keras model?**  
   Embedding rescaling inside the saved `.keras` model ensures training and inference always apply identical normalization, eliminating preprocessing mismatch bugs.

7. **What data augmentation techniques did you apply and why?**  
   Random horizontal flip, small rotation (`0.08`), zoom (`0.12`), translation (`0.08`), and brightness (`0.15`). These simulate real camera variations without altering the waste material label.

8. **Why didn't you use TrashNet alone for all 7 classes?**  
   TrashNet only has 6 classes (`cardboard`, `glass`, `metal`, `paper`, `plastic`, `trash`) and does **not** contain an `Organic` class. We integrated a separate Hugging Face Organic Waste dataset specifically for `Organic`.

9. **How did you prevent data leakage between train, validation, and test splits?**  
   We computed MD5 hashes for every valid image, removed 305 exact duplicates before splitting, and used stratified 70/15/15 splitting (`train_test_split` with `random_state=42`). Verified 0 MD5 overlap across splits.

10. **How did you handle class imbalance during training?**  
    We capped oversized classes at 600 images (`Organic`) and passed `sklearn` balanced `class_weight` values into `model.fit()`.

11. **Explain your two-phase training strategy.**  
    Phase 1 trains only the new classification head (`GlobalAveragePooling2D`, `Dropout(0.3)`, `Dense(7, softmax)`) for 12 epochs at `lr=1e-3` with the MobileNetV2 base frozen. Phase 2 unfreezes the top 30 layers (keeping `BatchNormalization` frozen) and fine-tunes for 8 epochs at `lr=1e-4`.

12. **Why keep `BatchNormalization` layers frozen during fine-tuning?**  
    Unfreezing `BatchNormalization` with a small dataset or batch size can corrupt learned running mean/variance statistics and destabilize pretrained features.

13. **How did you prevent overfitting?**  
    Transfer learning, `Dropout(0.3)`, data augmentation, `EarlyStopping(patience=4)`, `ReduceLROnPlateau`, and `ModelCheckpoint` saving only the best `val_accuracy`.

14. **What is the difference between Accuracy, Precision, Recall, and F1-Score?**  
    Accuracy is overall correct predictions; Precision is `TP / (TP + FP)` (how reliable a positive prediction is); Recall is `TP / (TP + FN)` (how many actual items of that class were found); F1-score is the harmonic mean of Precision and Recall.

15. **What were your actual test-set metrics?**  
    On 469 held-out test images: **86.14% Test Accuracy**, **87.81% Weighted Precision**, **86.14% Weighted Recall**, and **85.33% Weighted F1-Score**.

16. **What is a Confusion Matrix and what did yours reveal?**  
    It maps true labels vs. predicted labels. Ours showed strong performance on `Organic` (96.63% F1) and `Cardboard` (91.53% F1), with main confusion between visually similar `Plastic` and `Glass`, and lower recall on `General Trash` (30.0%) due to fewer samples.

17. **What does the Softmax activation function do?**  
    It converts raw logits from the final `Dense(7)` layer into a probability distribution summing to `1.0` across the 7 classes.

18. **Why is raw Softmax confidence alone unsafe for Unknown/OOD detection?**  
    Closed-set softmax classifiers can assign >90% probability to completely unrelated inputs (like random noise) because softmax normalizes relative logits across known classes.

19. **How does EcoSort AI's Unknown image rejection work?**  
    It combines 4 signals: top-1 confidence (`>= 0.50`), top-1 minus top-2 margin (`>= 0.12`), Shannon entropy (`<= 1.50`), and penultimate-layer (`global_avg_pool`) cosine similarity to class centroids (`>= 0.48`).

20. **How were the OOD thresholds selected?**  
    They were calibrated on the **validation split** (reducing False Rejection Rate from 20.95% to 9.52% while keeping 100% synthetic OOD rejection), never tuned on the test set.

21. **What is Shannon Entropy in this context?**  
    `H = -sum(p * log(p))` measures uncertainty across the 7-class probability distribution; higher entropy means the model is torn between multiple classes.

22. **How does the Flask backend load and serve the model efficiently?**  
    `WastePredictionService` loads `waste_classifier.keras` once as a singleton in memory and reuses it across all `/api/predict` requests, achieving ~237 ms mean latency on CPU.

23. **How are uploaded user images handled for privacy?**  
    Images are read into memory (`BytesIO`), validated by `image_validator.py`, classified, and discarded immediately—zero user images are written to disk.

24. **What security checks protect `/api/predict` and `/api/reports/`?**  
    Allowlisted extensions, Pillow `verify()` decoding, 10 MB size limits (`413` via `MAX_CONTENT_LENGTH`), blank/tiny image rejection, ZIP-slip path checks, and report filename allowlisting (`404` on traversal).

25. **How does the "Start AI Model Training" button avoid freezing the web app?**  
    `POST /api/train` checks a thread-safe lock (`409 Conflict` if already running), spawns a background `threading.Thread`, and the UI polls `GET /api/train/status` every 2.5 seconds.

26. **Why did you choose a database-free architecture?**  
    Eliminating external DBs removes setup friction, credentials, and network dependencies so the app runs 100% locally out of the box.

27. **Where are prediction history and dashboard analytics stored?**  
    In browser `localStorage` (`ecosort_prediction_history_v1`), storing only category, confidence, status, timestamp, and a compressed `<= 140px` thumbnail.

28. **How does the Smart Disposal Recommendation Engine work?**  
    It uses a local Python dictionary (`DISPOSAL_GUIDE_DATA`) providing non-misleading guidance (e.g., noting Plastic is conditionally recyclable by resin code and Paper must be clean and dry).

29. **What happens if the trained `.keras` model file is missing?**  
    `/api/health` and `/api/model/status` report `model_available: false`, and `/api/predict` returns HTTP `503` prompting the user to run training.

30. **What are the main limitations of the current system?**  
    It performs single-object classification (not multi-object detection), `General Trash` has fewer training samples (137), and municipal recycling rules vary locally.

31. **How could EcoSort AI be extended in the future?**  
    By integrating a lightweight object detector (YOLO) for multi-item bins, expanding `General Trash` data, and adding postal-code municipal recycling rules.

32. **How do you verify the system automatically?**  
    Via `python -m pytest tests/test_ecosort.py -v`, which tests DB-free compliance, zero split leakage, all 7 category predictions, edge cases, OOD rejection, API endpoints, and security controls.
