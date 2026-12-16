# Machine Learning Data Pipeline (`ml/data/`)

This module handles dataset inventory tracking, permitted downloads, image
quality & duplicate auditing, preprocessing, and leakage-free train/val/test splitting.

## Files
- `dataset_inventory.py`: Registry of investigated datasets, licenses, and suitability notes.
- `download_scin.py`: Downloads the permitted **Google SCIN** `LICENSE`, CSV metadata, and `body_parts_head_or_neck == "YES"` images from the public `dx-scin-public-data` bucket.
- `image_quality.py`: Checks image corruption, dimensions, exact (`MD5`) & perceptual (`dHash`) duplicates, blur (Laplacian variance), brightness, contrast, and OpenCV face detection.
- `preprocessing.py`: Audits raw data, removes corrupted/duplicate files, resizes images to `224x224` RGB, documents normalization parameters, and builds group-aware stratified splits (`case_id`-disjoint).
- `kaggle_loader.py`: Optional auditing & split helper if the user verifies the Kaggle dataset license and manually places images in `ml/data/raw/kaggle_skin_issues/`.
