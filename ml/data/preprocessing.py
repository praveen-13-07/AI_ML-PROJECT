"""Modular preprocessing and leakage-free splitting pipeline for Google SCIN.

This module:
1. Merges `scin_cases.csv` and `scin_labels.csv` on `case_id`.
2. Filters the `body_parts_head_or_neck == "YES"` subset.
3. Audits every image for corruption, dimensions, blur, lighting, face presence,
   exact duplicates (MD5), and perceptual near-duplicates (dHash).
4. Removes corrupted files and exact duplicates while tracking what was removed.
5. Resizes valid images to 224x224 RGB and documents pixel normalization &
   augmentation parameters for Phase 3 PyTorch training.
6. Creates reproducible 70% train / 15% validation / 15% test splits grouped by
   both `case_id` (same person/contribution) and `dhash_hex` (near-duplicates)
   so zero data leakage occurs across splits.
"""

import ast
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.model_selection import StratifiedGroupKFold

from ml.data.image_quality import audit_image_file, audit_result_to_dict


TARGET_IMAGE_SIZE = (224, 224)
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
RANDOM_SEED = 42


def parse_top_condition(weighted_label_str: Any) -> tuple[str | None, float]:
    """Extract the highest-weighted dermatologist skin condition and its weight."""
    if pd.isna(weighted_label_str):
        return None, 0.0
    raw = str(weighted_label_str).strip()
    if not raw or raw == "{}":
        return None, 0.0
    try:
        parsed = ast.literal_eval(raw)
    except (ValueError, SyntaxError):
        return None, 0.0
    if not isinstance(parsed, dict) or not parsed:
        return None, 0.0
    top_name, top_weight = max(parsed.items(), key=lambda item: float(item[1]))
    return str(top_name), float(top_weight)


def build_leakage_groups(df: pd.DataFrame) -> pd.Series:
    """Assign a shared group ID whenever rows share a `case_id` OR `dhash_hex`.

    Beginner explanation:
    One person (`case_id`) can upload up to 3 photos, and occasionally two
    different submissions may contain the same photo (`dhash_hex`). Using a
    connected-components grouping ensures that all linked rows land in the
    exact same split (train, val, or test), preventing data leakage.
    """
    parent: dict[int, int] = {i: i for i in range(len(df))}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_case: dict[str, list[int]] = defaultdict(list)
    by_dhash: dict[str, list[int]] = defaultdict(list)

    for idx, row in enumerate(df.itertuples(index=False)):
        by_case[str(row.case_id)].append(idx)
        dhash = str(getattr(row, "dhash_hex", "") or "")
        if dhash:
            by_dhash[dhash].append(idx)

    for indices in by_case.values():
        first = indices[0]
        for other in indices[1:]:
            union(first, other)

    for indices in by_dhash.values():
        first = indices[0]
        for other in indices[1:]:
            union(first, other)

    return pd.Series([f"grp_{find(i)}" for i in range(len(df))], index=df.index)


def create_group_stratified_splits(
    df: pd.DataFrame,
    stratify_col: str,
    group_col: str = "leakage_group_id",
    random_state: int = RANDOM_SEED,
) -> pd.DataFrame:
    """Split a DataFrame into ~70% train, ~15% val, ~15% test without group leakage."""
    work_df = df.copy().reset_index(drop=True)
    y = work_df[stratify_col].astype(str)
    groups = work_df[group_col].astype(str)

    # First split: 70% train vs 30% temp (roughly 70 / 30 via 10-fold StratifiedGroupKFold).
    # Using 10 folds gives 7 folds train (70%), 1.5 -> let's use 20 folds:
    # 14 folds = 70% train, 3 folds = 15% val, 3 folds = 15% test!
    n_unique_groups = groups.nunique()
    n_splits = min(20, n_unique_groups)
    if n_splits < 3:
        raise ValueError("Need at least 3 distinct groups to create train/val/test splits.")

    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    split_labels = np.array(["train"] * len(work_df), dtype=object)

    val_fold_count = max(1, round(n_splits * 0.15))
    test_fold_count = max(1, round(n_splits * 0.15))

    for fold_idx, (_, fold_val_idx) in enumerate(sgkf.split(work_df, y, groups)):
        if fold_idx < test_fold_count:
            split_labels[fold_val_idx] = "test"
        elif fold_idx < test_fold_count + val_fold_count:
            split_labels[fold_val_idx] = "val"
        else:
            split_labels[fold_val_idx] = "train"

    work_df["split"] = split_labels
    return work_df


def resize_and_save_rgb(src_path: Path, dst_path: Path, size: tuple[int, int] = TARGET_IMAGE_SIZE) -> bool:
    """Open an image, normalize orientation to RGB, resize to `size`, and save PNG."""
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with Image.open(src_path) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")
            resized = img.resize(size, Image.Resampling.LANCZOS)
            resized.save(dst_path, format="PNG", optimize=True)
        return True
    except Exception:
        return False


def preprocess_scin_head_neck(
    raw_dir: Path,
    processed_dir: Path,
    max_workers: int = 8,
) -> dict[str, Any]:
    """Run full audit, cleaning, resizing, and leakage-free splitting for SCIN head/neck."""
    cases_path = raw_dir / "scin_cases.csv"
    labels_path = raw_dir / "scin_labels.csv"
    if not cases_path.exists() or not labels_path.exists():
        raise FileNotFoundError(
            f"SCIN CSVs not found in {raw_dir}. Run `python -m ml.data.download_scin` first."
        )

    cases_df = pd.read_csv(cases_path)
    labels_df = pd.read_csv(labels_path)
    merged = cases_df.merge(labels_df, on="case_id", how="inner")
    hn = merged[merged["body_parts_head_or_neck"] == "YES"].copy()

    # Expand 1..3 image paths per case into image-level records.
    records: list[dict[str, Any]] = []
    for _, row in hn.iterrows():
        top_cond, top_weight = parse_top_condition(row.get("weighted_skin_condition_label"))
        for slot_idx, col in enumerate(["image_1_path", "image_2_path", "image_3_path"], start=1):
            rel_path = row.get(col)
            if pd.notna(rel_path) and str(rel_path).strip():
                rel_str = str(rel_path).strip()
                records.append(
                    {
                        "case_id": str(row["case_id"]),
                        "image_slot": slot_idx,
                        "relative_raw_path": rel_str,
                        "raw_path": str(raw_dir / rel_str),
                        "shot_type": row.get(f"image_{slot_idx}_shot_type"),
                        "age_group": row.get("age_group"),
                        "sex_at_birth": row.get("sex_at_birth"),
                        "fitzpatrick_skin_type": row.get("fitzpatrick_skin_type"),
                        "derm_fitzpatrick_1": row.get("dermatologist_fitzpatrick_skin_type_label_1"),
                        "monk_skin_tone_us": row.get("monk_skin_tone_label_us"),
                        "textures_raised_or_bumpy": int(row.get("textures_raised_or_bumpy") == "YES"),
                        "textures_flat": int(row.get("textures_flat") == "YES"),
                        "textures_rough_or_flaky": int(row.get("textures_rough_or_flaky") == "YES"),
                        "textures_fluid_filled": int(row.get("textures_fluid_filled") == "YES"),
                        "symptom_darkening": int(row.get("condition_symptoms_darkening") == "YES"),
                        "top_condition": top_cond,
                        "top_condition_weight": top_weight,
                        "has_condition_label": top_cond is not None,
                    }
                )

    audit_df = pd.DataFrame(records)

    # Run Pillow + OpenCV quality audit across all image files.
    audit_results: dict[int, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_map = {
            pool.submit(audit_image_file, Path(row["raw_path"])): idx
            for idx, row in audit_df.iterrows()
        }
        for future in as_completed(future_map):
            idx = future_map[future]
            audit_results[idx] = audit_result_to_dict(future.result())

    metrics_df = pd.DataFrame.from_dict(audit_results, orient="index").sort_index()
    full_audit_df = pd.concat([audit_df, metrics_df], axis=1)

    # Mark exact MD5 duplicates and perceptual dHash duplicates.
    full_audit_df["is_exact_md5_duplicate"] = False
    valid_mask = full_audit_df["is_valid"] == True  # noqa: E712
    full_audit_df.loc[valid_mask, "is_exact_md5_duplicate"] = full_audit_df.loc[
        valid_mask
    ].duplicated(subset=["md5_hash"], keep="first")

    full_audit_df["is_near_dhash_duplicate"] = False
    full_audit_df.loc[valid_mask, "is_near_dhash_duplicate"] = full_audit_df.loc[
        valid_mask
    ].duplicated(subset=["dhash_hex"], keep="first")

    processed_dir.mkdir(parents=True, exist_ok=True)
    full_audit_df.to_csv(processed_dir / "audit_all.csv", index=False)

    # Filter out invalid/corrupted files and exact MD5 duplicates.
    cleaned_df = full_audit_df[
        (full_audit_df["is_valid"] == True) & (~full_audit_df["is_exact_md5_duplicate"])  # noqa: E712
    ].copy().reset_index(drop=True)

    # Build leakage groups combining `case_id` + `dhash_hex` before splitting.
    cleaned_df["leakage_group_id"] = build_leakage_groups(cleaned_df)

    # Resize valid cleaned images to 224x224 RGB PNGs.
    images_out_dir = processed_dir / "images"
    processed_paths: list[str] = []
    resize_ok: list[bool] = []
    for row in cleaned_df.itertuples(index=False):
        src = Path(row.raw_path)
        out_name = f"{row.case_id}_slot{row.image_slot}_{src.stem}.png"
        dst = images_out_dir / out_name
        ok = dst.exists() or resize_and_save_rgb(src, dst, size=TARGET_IMAGE_SIZE)
        processed_paths.append(str(dst.relative_to(processed_dir).as_posix()))
        resize_ok.append(ok)

    cleaned_df["processed_rel_path"] = processed_paths
    cleaned_df = cleaned_df[pd.Series(resize_ok, index=cleaned_df.index)].copy().reset_index(drop=True)

    # Stratify by primary observable texture attribute `textures_raised_or_bumpy`
    # while keeping every `leakage_group_id` strictly within one split.
    split_df = create_group_stratified_splits(
        cleaned_df,
        stratify_col="textures_raised_or_bumpy",
        group_col="leakage_group_id",
        random_state=RANDOM_SEED,
    )

    train_df = split_df[split_df["split"] == "train"].copy()
    val_df = split_df[split_df["split"] == "val"].copy()
    test_df = split_df[split_df["split"] == "test"].copy()

    # Assert zero leakage by case_id and by perceptual hash across splits.
    assert set(train_df["case_id"]).isdisjoint(val_df["case_id"]), "Leakage: train/val case_id overlap!"
    assert set(train_df["case_id"]).isdisjoint(test_df["case_id"]), "Leakage: train/test case_id overlap!"
    assert set(val_df["case_id"]).isdisjoint(test_df["case_id"]), "Leakage: val/test case_id overlap!"
    assert set(train_df["dhash_hex"]).isdisjoint(test_df["dhash_hex"]), "Leakage: train/test dHash overlap!"

    split_df.to_csv(processed_dir / "cleaned_metadata.csv", index=False)
    train_df.to_csv(processed_dir / "train.csv", index=False)
    val_df.to_csv(processed_dir / "val.csv", index=False)
    test_df.to_csv(processed_dir / "test.csv", index=False)

    summary = {
        "dataset": "Google SCIN Head-or-Neck Subset",
        "license": "SCIN Data Use Public License",
        "total_head_neck_cases": int(len(hn)),
        "total_image_records_audited": int(len(full_audit_df)),
        "corrupted_or_missing_images": int((~full_audit_df["is_valid"]).sum()),
        "exact_md5_duplicates_removed": int(full_audit_df["is_exact_md5_duplicate"].sum()),
        "near_dhash_duplicates_flagged": int(full_audit_df["is_near_dhash_duplicate"].sum()),
        "cleaned_images_retained": int(len(split_df)),
        "unique_cases_retained": int(split_df["case_id"].nunique()),
        "missing_condition_labels": int((~split_df["has_condition_label"]).sum()),
        "missing_fitzpatrick_self_reported": int(
            split_df["fitzpatrick_skin_type"].isna().sum()
            + (split_df["fitzpatrick_skin_type"] == "NONE_IDENTIFIED").sum()
        ),
        "preprocessing": {
            "target_size": list(TARGET_IMAGE_SIZE),
            "color_space": "RGB",
            "exif_auto_oriented": True,
            "pixel_normalization": {
                "scale": "0.0_to_1.0",
                "mean": IMAGENET_MEAN,
                "std": IMAGENET_STD,
            },
            "planned_train_augmentations": [
                "RandomHorizontalFlip(p=0.5)",
                "RandomRotation(degrees=10)",
                "ColorJitter(brightness=0.1, contrast=0.1) - hue/saturation kept fixed to preserve skin tone and redness",
            ],
        },
        "splits": {
            "random_seed": RANDOM_SEED,
            "grouping_keys": ["case_id", "dhash_hex"],
            "train_images": int(len(train_df)),
            "train_cases": int(train_df["case_id"].nunique()),
            "val_images": int(len(val_df)),
            "val_cases": int(val_df["case_id"].nunique()),
            "test_images": int(len(test_df)),
            "test_cases": int(test_df["case_id"].nunique()),
            "case_id_leakage_verified_zero": True,
        },
    }
    (processed_dir / "preprocessing_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    raw_scin_dir = project_root / "ml" / "data" / "raw" / "scin"
    processed_scin_dir = project_root / "ml" / "data" / "processed" / "scin_head_neck"
    result = preprocess_scin_head_neck(raw_scin_dir, processed_scin_dir)
    print(json.dumps(result, indent=2))
