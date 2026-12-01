# EcoSort AI — Dataset Information

## Sources & Attribution

1. **TrashNet (Resized)**
   - **Source:** [garythung/trashnet](https://github.com/garythung/trashnet) (Mirror: Hugging Face `garythung/trashnet`)
   - **License:** MIT / Academic Research
   - **Provided Classes:** `cardboard`, `glass`, `metal`, `paper`, `plastic`, `trash`
   - **Note:** TrashNet does **not** include an Organic waste class.

2. **Organic Waste Classification Dataset (Hugging Face)**
   - **Source:** [bryandts/waste_organic_anorganic_classification](https://huggingface.co/datasets/bryandts/waste_organic_anorganic_classification)
   - **License:** Public Research Dataset (Hugging Face Hub)
   - **Provided Classes Used:** `O` (Organic waste) — mapped exclusively to `Organic`.

## Prepared Dataset Summary

- **Total Valid Unique Images:** 3,124 (after removing 305 MD5 duplicates)
- **Split Ratios:** 70% Training / 15% Validation / 15% Testing (stratified by class)

| Category | Train | Validation | Test | Total |
| :--- | :---: | :---: | :---: | :---: |
| Cardboard | 282 | 60 | 61 | 403 |
| General Trash | 96 | 21 | 20 | 137 |
| Glass | 350 | 75 | 76 | 501 |
| Metal | 286 | 62 | 61 | 409 |
| Organic | 420 | 90 | 90 | 600 |
| Paper | 416 | 89 | 89 | 594 |
| Plastic | 336 | 72 | 72 | 480 |
| **Total** | **2,186** | **469** | **469** | **3,124** |
