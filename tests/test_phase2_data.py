"""Phase 2 tests for image quality auditing, deduplication, and leakage-free splitting."""

from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from ml.data.dataset_inventory import DATASET_INVENTORY
from ml.data.image_quality import audit_image_file
from ml.data.preprocessing import (
    build_leakage_groups,
    create_group_stratified_splits,
    parse_top_condition,
    resize_and_save_rgb,
)


def _create_synthetic_png(path: Path, color: tuple[int, int, int], size: tuple[int, int] = (80, 60)) -> None:
    """Create a small deterministic image fixture for unit testing."""
    arr = np.zeros((size[1], size[0], 3), dtype=np.uint8)
    arr[:, :] = color
    # Add a deterministic checkerboard gradient so dHash and Laplacian variance are non-zero.
    arr[::2, ::2, 0] = (color[0] + 40) % 255
    arr[1::2, 1::2, 1] = (color[1] + 70) % 255
    Image.fromarray(arr, mode="RGB").save(path, format="PNG")


def test_dataset_inventory_has_all_four_sources() -> None:
    """Ensure all four documented datasets are inventoried with honest license notes."""
    keys = {record.key for record in DATASET_INVENTORY}
    assert {
        "kaggle_skin_issues_v2",
        "google_scin_head_neck",
        "fitzpatrick17k",
        "ham10000",
    }.issubset(keys)
    kaggle = next(r for r in DATASET_INVENTORY if r.key == "kaggle_skin_issues_v2")
    assert kaggle.permitted_for_auto_download is False
    assert kaggle.requires_auth is True


def test_audit_detects_corrupted_and_duplicate_images(tmp_path: Path) -> None:
    """Verify corrupted files are rejected and identical files share MD5/dHash."""
    valid_a = tmp_path / "a.png"
    valid_b = tmp_path / "b.png"
    corrupt = tmp_path / "corrupt.png"

    _create_synthetic_png(valid_a, (120, 90, 80))
    _create_synthetic_png(valid_b, (120, 90, 80))
    corrupt.write_bytes(b"not_a_real_png_header")

    res_a = audit_image_file(valid_a)
    res_b = audit_image_file(valid_b)
    res_c = audit_image_file(corrupt)

    assert res_a.is_valid is True
    assert res_a.width == 80 and res_a.height == 60
    assert res_a.md5_hash == res_b.md5_hash
    assert res_a.dhash_hex == res_b.dhash_hex
    assert res_c.is_valid is False
    assert res_c.error_reason.startswith("corrupted_image")


def test_resize_and_save_rgb_creates_expected_dimensions(tmp_path: Path) -> None:
    """Verify resized outputs are valid 224x224 RGB PNGs."""
    src = tmp_path / "src.png"
    dst = tmp_path / "out" / "resized.png"
    _create_synthetic_png(src, (100, 140, 180), size=(120, 90))

    assert resize_and_save_rgb(src, dst, size=(224, 224)) is True
    with Image.open(dst) as img:
        assert img.size == (224, 224)
        assert img.mode == "RGB"


def test_parse_top_condition_handles_missing_and_valid_dicts() -> None:
    """Verify weighted SCIN condition parsing handles empty and valid payloads."""
    assert parse_top_condition(None) == (None, 0.0)
    assert parse_top_condition("{}") == (None, 0.0)
    cond, weight = parse_top_condition("{'Acne': 0.65, 'Rosacea': 0.35}")
    assert cond == "Acne"
    assert weight == 0.65


def test_group_stratified_split_prevents_case_and_dhash_leakage() -> None:
    """Verify no case_id or dHash crosses train, validation, or test splits."""
    rows = []
    # Create 24 synthetic cases with 2 images each and balanced binary labels.
    for case_num in range(24):
        label = case_num % 2
        for slot in (1, 2):
            rows.append(
                {
                    "case_id": f"case_{case_num:03d}",
                    "dhash_hex": f"hash_{case_num:03d}_{slot}",
                    "target": label,
                }
            )
    # Also force one shared dhash across two different case_ids to test cross-case grouping.
    rows[1]["dhash_hex"] = rows[2]["dhash_hex"]

    df = pd.DataFrame(rows)
    df["leakage_group_id"] = build_leakage_groups(df)
    split_df = create_group_stratified_splits(
        df, stratify_col="target", group_col="leakage_group_id", random_state=42
    )

    train_df = split_df[split_df["split"] == "train"]
    val_df = split_df[split_df["split"] == "val"]
    test_df = split_df[split_df["split"] == "test"]

    assert not train_df.empty and not val_df.empty and not test_df.empty
    assert set(train_df["case_id"]).isdisjoint(val_df["case_id"])
    assert set(train_df["case_id"]).isdisjoint(test_df["case_id"])
    assert set(val_df["case_id"]).isdisjoint(test_df["case_id"])
    assert set(train_df["dhash_hex"]).isdisjoint(val_df["dhash_hex"])
    assert set(train_df["dhash_hex"]).isdisjoint(test_df["dhash_hex"])
    assert set(val_df["dhash_hex"]).isdisjoint(test_df["dhash_hex"])


def test_processed_scin_splits_have_zero_leakage() -> None:
    """Verify the generated SCIN processed splits have no case_id or dhash leakage."""
    proc_dir = Path(__file__).resolve().parents[1] / "ml" / "data" / "processed" / "scin_head_neck"
    train_path = proc_dir / "train.csv"
    val_path = proc_dir / "val.csv"
    test_path = proc_dir / "test.csv"
    assert train_path.exists() and val_path.exists() and test_path.exists()

    train_df = pd.read_csv(train_path)
    val_df = pd.read_csv(val_path)
    test_df = pd.read_csv(test_path)

    assert len(train_df) == 1101
    assert len(val_df) == 237
    assert len(test_df) == 237
    assert set(train_df["case_id"]).isdisjoint(val_df["case_id"])
    assert set(train_df["case_id"]).isdisjoint(test_df["case_id"])
    assert set(val_df["case_id"]).isdisjoint(test_df["case_id"])
    assert set(train_df["dhash_hex"]).isdisjoint(val_df["dhash_hex"])
    assert set(train_df["dhash_hex"]).isdisjoint(test_df["dhash_hex"])
    assert set(val_df["dhash_hex"]).isdisjoint(test_df["dhash_hex"])

