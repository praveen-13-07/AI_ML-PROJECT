"""Optional loader and leakage-safe preprocessor for Kaggle Skin Issues Dataset.

This module does NOT download the dataset automatically because Kaggle requires
user authentication and the Kaggle API currently reports `licenseName='Unknown'`.
Once the user verifies the license and extracts the dataset manually under
`ml/data/raw/kaggle_skin_issues/`, this script audits corrupted images,
deduplicates by MD5/dHash, resizes to 224x224 RGB, and creates leakage-safe splits
grouped by perceptual hash (`dhash_hex`).
"""

import json
from pathlib import Path
from typing import Any

import pandas as pd

from ml.data.image_quality import audit_image_file, audit_result_to_dict
from ml.data.preprocessing import (
    RANDOM_SEED,
    TARGET_IMAGE_SIZE,
    create_group_stratified_splits,
    resize_and_save_rgb,
)


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def scan_folder_dataset(raw_dir: Path) -> pd.DataFrame:
    """Scan class subdirectories inside `raw_dir` and return image path + label rows."""
    if not raw_dir.exists():
        raise FileNotFoundError(
            f"Directory not found: {raw_dir}. Please verify the Kaggle dataset license "
            "and extract the dataset folders (Acne, Blackheads, Dark Spots, Pores, Wrinkles) here."
        )

    rows: list[dict[str, str]] = []
    for class_dir in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
        label = class_dir.name
        for file_path in sorted(class_dir.rglob("*")):
            if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
                rows.append({"label": label, "raw_path": str(file_path)})

    return pd.DataFrame(rows)


def preprocess_kaggle_skin_issues(raw_dir: Path, processed_dir: Path) -> dict[str, Any]:
    """Audit, clean, resize, and split a manually downloaded Kaggle Skin Issues folder."""
    df = scan_folder_dataset(raw_dir)
    if df.empty:
        raise ValueError(f"No supported image files found inside {raw_dir}.")

    audits = [audit_result_to_dict(audit_image_file(Path(p))) for p in df["raw_path"]]
    audit_df = pd.concat([df, pd.DataFrame(audits)], axis=1)

    valid_mask = audit_df["is_valid"] == True  # noqa: E712
    audit_df["is_exact_md5_duplicate"] = False
    audit_df.loc[valid_mask, "is_exact_md5_duplicate"] = audit_df.loc[valid_mask].duplicated(
        subset=["md5_hash"], keep="first"
    )

    processed_dir.mkdir(parents=True, exist_ok=True)
    audit_df.to_csv(processed_dir / "audit_all.csv", index=False)

    cleaned = audit_df[
        valid_mask & (~audit_df["is_exact_md5_duplicate"])
    ].copy().reset_index(drop=True)

    # Group by perceptual dHash so augmented/near-duplicate variants stay in the same split.
    cleaned["leakage_group_id"] = "dhash_" + cleaned["dhash_hex"].astype(str)

    images_out_dir = processed_dir / "images"
    rel_paths: list[str] = []
    ok_flags: list[bool] = []
    for idx, row in cleaned.iterrows():
        src = Path(row["raw_path"])
        dst = images_out_dir / str(row["label"]) / f"{idx:05d}_{src.stem}.png"
        ok = dst.exists() or resize_and_save_rgb(src, dst, size=TARGET_IMAGE_SIZE)
        rel_paths.append(str(dst.relative_to(processed_dir).as_posix()))
        ok_flags.append(ok)

    cleaned["processed_rel_path"] = rel_paths
    cleaned = cleaned[pd.Series(ok_flags, index=cleaned.index)].copy().reset_index(drop=True)

    split_df = create_group_stratified_splits(
        cleaned,
        stratify_col="label",
        group_col="leakage_group_id",
        random_state=RANDOM_SEED,
    )
    split_df.to_csv(processed_dir / "cleaned_metadata.csv", index=False)
    split_df[split_df["split"] == "train"].to_csv(processed_dir / "train.csv", index=False)
    split_df[split_df["split"] == "val"].to_csv(processed_dir / "val.csv", index=False)
    split_df[split_df["split"] == "test"].to_csv(processed_dir / "test.csv", index=False)

    summary = {
        "dataset": "Kaggle Skin Issues Dataset (User Verified)",
        "total_scanned": int(len(audit_df)),
        "corrupted_images": int((~valid_mask).sum()),
        "exact_duplicates_removed": int(audit_df["is_exact_md5_duplicate"].sum()),
        "cleaned_retained": int(len(split_df)),
        "class_counts": split_df["label"].value_counts().to_dict(),
        "split_counts": split_df["split"].value_counts().to_dict(),
    }
    (processed_dir / "preprocessing_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    raw_kaggle = project_root / "ml" / "data" / "raw" / "kaggle_skin_issues"
    processed_kaggle = project_root / "ml" / "data" / "processed" / "kaggle_skin_issues"
    if not raw_kaggle.exists():
        print(
            "Kaggle Skin Issues folder not found at:",
            raw_kaggle,
            "\nSee docs/dataset_inventory.md for license verification and manual download steps.",
        )
    else:
        print(json.dumps(preprocess_kaggle_skin_issues(raw_kaggle, processed_kaggle), indent=2))
