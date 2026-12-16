# Phase 2 Report — Dataset Collection, Preprocessing & EDA

## 1. Dataset Collection & License Audit Summary

1. **Google SCIN (`google/scin` — Head-or-Neck Subset)** — **Downloaded & Preprocessed**
   - **License:** SCIN Data Use Public License (open access, attribution required, strict ban on re-identification).
   - **Scope:** Filtered `body_parts_head_or_neck == "YES"` from 5,033 total SCIN cases -> **737 cases** (**1,581 image paths** downloaded with 0 HTTP failures).
   - **Why selected for Phase 2:** Genuine consented human skin photos with contributor grouping (`case_id`), texture & darkening symptom tags, dermatologist condition labels, and Fitzpatrick + Monk skin tone fairness annotations.
2. **Kaggle Skin Issues Dataset (`ahmedismaiil/skin-issues-version-2-dataset-balanced`)** — **Not Auto-Downloaded**
   - **Details:** 9,770 images across Acne (2,060), Blackheads (1,970), Dark Spots (2,126), Pores (1,632), Wrinkles (1,982).
   - **Why held for manual user action:** Requires Kaggle authentication AND currently lists `licenseName: "Unknown"` via the Kaggle API. See [dataset_inventory.md](dataset_inventory.md) for license verification and manual download instructions. Once placed in `ml/data/raw/kaggle_skin_issues/`, run `python -m ml.data.kaggle_loader` and `ml/notebooks/02_kaggle_skin_issues_eda_template.ipynb`.
3. **Fitzpatrick17k (`mattgroh/fitzpatrick17k`)** — **Metadata Audited Only**
   - **License:** CC BY-NC-SA 3.0; 16,577 CSV rows pointing to external dermatology atlas URLs across 114 clinical conditions.
4. **HAM10000 (ISIC Archive)** — **Excluded from Facial Cosmetic Modeling**
   - **License:** CC BY-NC 4.0; 10,015 dermatoscopic skin lesion images (not facial selfies).

---

## 2. Preprocessing & Quality Audit (`ml/data/processed/scin_head_neck/`)

- **Corrupted / unreadable images:** `0` out of `1,581` audited images.
- **Exact duplicates removed (MD5 hash):** `6` identical image files removed -> **`1,575` cleaned images** across **`733` unique `case_id`s**.
- **Near-duplicates flagged (64-bit dHash):** `10` near-duplicate pairs flagged and grouped into the same `leakage_group_id` so they cannot split across train/val/test.
- **Image dimensions & quality (raw before resizing):**
  - Width: min `107 px`, median `810 px`, max `1,080 px`
  - Height: min `167 px`, median `1,080 px`, max `1,080 px`
  - Laplacian blur variance: median `83.66` (min `3.31`, max `3595.73`)
  - Grayscale brightness mean: `121.36` (range `7.23` to `196.99`)
  - OpenCV frontal face detected (`>=1` face): `207 / 1,575` (`13.1%`) — expected because many SCIN donations are close-up cheek, forehead, or neck crops rather than full-face portraits.
- **Standardization:** EXIF-auto-oriented, converted to `RGB`, and resized cleanly to `224 x 224` PNGs (`Image.Resampling.LANCZOS`). Pixel scaling (`[0, 1]`) and ImageNet normalization (`mean=[0.485, 0.456, 0.406]`, `std=[0.229, 0.224, 0.225]`) are documented for Phase 3 PyTorch loaders.

---

## 3. Class Imbalance, Missing Labels & Skin Tone Findings

- **Observable Texture / Symptom Imbalance (`1,575` cleaned images):**
  - `textures_raised_or_bumpy`: `1,181` positive (`75.0%`), `394` negative (`3.0 : 1` imbalance)
  - `textures_rough_or_flaky`: `486` positive (`30.9%`), `1,089` negative (`2.24 : 1` imbalance)
  - `textures_flat`: `316` positive (`20.1%`), `1,259` negative (`3.98 : 1` imbalance)
  - `textures_fluid_filled`: `302` positive (`19.2%`), `1,273` negative (`4.22 : 1` imbalance)
  - `symptom_darkening`: `203` positive (`12.9%`), `1,372` negative (`6.76 : 1` imbalance)
- **Missing Metadata:**
  - `top_condition` missing/ungradable: `653 / 1,575` images (`41.46%`)
  - Self-reported `fitzpatrick_skin_type` missing or `NONE_IDENTIFIED`: `715 / 1,575` images (`45.40%`)
- **Skin Tone Representation (Fairness Baseline):**
  - Self-reported Fitzpatrick (where provided): `FST3` (`286`), `FST2` (`221`), `FST4` (`153`), `FST5` (`84`), `FST1` (`69`), `FST6` (`47`). Notice `FST5` and `FST6` (darker skin tones) are under-represented.
  - Estimated Monk Skin Tone (US): concentrated in MST 2–4 (`509`, `447`, `213`), with sparse MST 7–9 (`47`, `19`, `1`) and zero MST 10.

---

## 4. Leakage-Free Train / Validation / Test Splits

Grouped strictly by `leakage_group_id` (connected components of `case_id` + `dhash_hex`) using `StratifiedGroupKFold` (`random_state=42`):

| Split | Images | Unique `case_id`s | `textures_raised_or_bumpy` Positive % |
| :--- | :---: | :---: | :---: |
| `train.csv` | `1,101` (69.9%) | `513` | `75.11%` |
| `val.csv` | `237` (15.0%) | `110` | `74.68%` |
| `test.csv` | `237` (15.0%) | `110` | `74.68%` |

**Verified:** `0` overlapping `case_id`s and `0` overlapping `dhash_hex` across all three splits.
