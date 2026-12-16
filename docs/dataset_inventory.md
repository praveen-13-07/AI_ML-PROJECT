# DermaAI Dataset Inventory & Licensing Report (Phase 2)

This document records the availability, licensing verification, structure, and suitability of all facial and dermatological skin datasets investigated in Phase 2.

> **Scientific & Legal Policy:** DermaAI only downloads datasets whose licensing permits research/educational use without bypassing authentication. Datasets with unclear licenses or required credentials are documented with manual verification and download instructions. Incompatible datasets are **not** combined.

---

## 1. Dataset Inventory Summary

| Dataset Name | Source URL | Total Records / Images | Target Classes / Labels | Annotation Type | Verified License | Phase 2 Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Kaggle Skin Issues Dataset (v2 Balanced)** | [kaggle.com/datasets/ahmedismaiil/skin-issues-version-2-dataset-balanced](https://www.kaggle.com/datasets/ahmedismaiil/skin-issues-version-2-dataset-balanced) | 9,770 images (~435 MB) | Acne (2,060), Blackheads (1,970), Dark Spots (2,126), Pores (1,632), Wrinkles (1,982) | Folder-level class labels | **`Unknown`** (listed as `Unknown` in Kaggle API metadata) | **Pending user license verification & manual Kaggle download** (requires Kaggle auth) |
| **Google SCIN (Skin Condition Image Network)** | [huggingface.co/datasets/google/scin](https://huggingface.co/datasets/google/scin) / [github.com/google-research-datasets/scin](https://github.com/google-research-datasets/scin) | 5,033 cases (~10,400+ images); **737 head-or-neck cases (1,581 image paths)** | Clinical dermatology conditions (`weighted_skin_condition_label`), textures (`raised_or_bumpy`, `flat`, `rough_or_flaky`, `fluid_filled`), darkening symptom, Fitzpatrick & Monk skin tones | Case CSV (`scin_cases.csv`), dermatologist label CSV (`scin_labels.csv`), `case_id` grouping | **SCIN Data Use Public License** (attribution required; re-identification strictly prohibited) | **Downloaded & preprocessed** (permitted open access, no auth required; head-or-neck subset) |
| **Fitzpatrick17k** | [github.com/mattgroh/fitzpatrick17k](https://github.com/mattgroh/fitzpatrick17k) | 16,577 entries | 114 clinical skin conditions + Fitzpatrick skin type (1–6) | CSV (`fitzpatrick17k.csv`) pointing to external image URLs (DermaAmin & Atlas Dermatologico) | **CC BY-NC-SA 3.0** (NonCommercial-ShareAlike) | **Metadata inspected only** (external URLs, clinical atlas focus, ShareAlike/NC constraints) |
| **HAM10000 (ISIC Archive)** | [challenge.isic-archive.com/data](https://challenge.isic-archive.com/data/) | 10,015 dermatoscopic images (8,838 distinct lesions) | 7 pigmented lesion categories (melanoma, melanocytic nevi, BCC, etc.) | Lesion-level CSV + dermatoscopic images | **CC BY-NC 4.0** (Attribution-NonCommercial) | **Excluded from facial cosmetic modeling** (dermatoscopic lesion research only) |

---

## 2. Why Datasets Are Not Blindly Combined

1. **Modality mismatch:** HAM10000 contains magnified dermatoscopic lesion images; Fitzpatrick17k contains clinical atlas photos; SCIN contains crowdsourced smartphone photos; Kaggle Skin Issues contains cropped/close-up cosmetic skin patches.
2. **Label taxonomy mismatch:** SCIN labels clinical dermatology conditions (e.g., Eczema, Urticaria, Folliculitis, Acne, Rosacea) and physical texture/symptom tags (`raised_or_bumpy`, `rough_or_flaky`, `darkening`), whereas Kaggle Skin Issues targets cosmetic categories (Acne, Blackheads, Dark Spots, Pores, Wrinkles).
3. **License incompatibility:** Mixing `CC BY-NC-SA 3.0` (ShareAlike), `SCIN Data Use License` (non-reidentification), and `Unknown` licenses without separation would create legal ambiguity.

---

## 3. Manual Download & License Verification Instructions for Kaggle Skin Issues Dataset

Because `ahmedismaiil/skin-issues-version-2-dataset-balanced` currently reports `"licenseName": "Unknown"` via the Kaggle API and requires a Kaggle account to download:

1. **Verify the dataset terms & source attribution** on the [Kaggle dataset page](https://www.kaggle.com/datasets/ahmedismaiil/skin-issues-version-2-dataset-balanced) before using it for any purpose beyond personal/educational inspection.
2. **Download manually via browser or Kaggle CLI:**
   - **Browser:** Sign in to Kaggle, click **Download**, and extract the archive into `ml/data/raw/kaggle_skin_issues/` so class folders (`Acne/`, `Blackheads/`, `Dark Spots/`, `Pores/`, `Wrinkles/`) sit inside `ml/data/raw/kaggle_skin_issues/`.
   - **Kaggle CLI (if preferred):**
     1. Go to Kaggle Account Settings -> **Create New Token** to download `kaggle.json`.
     2. Place it at `C:\Users\<YourUser>\.kaggle\kaggle.json`.
     3. Run:
        ```powershell
        pip install kaggle
        kaggle datasets download -d ahmedismaiil/skin-issues-version-2-dataset-balanced -p ml/data/raw/kaggle_skin_issues --unzip
        ```
3. **Inspect & preprocess once downloaded:** Run the modular preprocessing script or `ml/notebooks/02_kaggle_skin_issues_eda_template.ipynb` to audit duplicates, image quality, and leakage-safe splits.
