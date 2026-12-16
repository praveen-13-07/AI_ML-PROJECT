"""Permitted downloader for the Google SCIN (Skin Condition Image Network) dataset.

Downloads the official SCIN Data Use License, case/label CSV metadata, and
the `body_parts_head_or_neck == "YES"` subset of images from the open-access
`dx-scin-public-data` Google Cloud Storage bucket (no authentication required).

License note:
- Released under the SCIN Data Use Public License.
- Re-identification or re-linking of individual contributors is strictly prohibited.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import json
import sys

import httpx
import pandas as pd


SCIN_BUCKET_BASE = "https://storage.googleapis.com/dx-scin-public-data"
SCIN_LICENSE_URL = "https://raw.githubusercontent.com/google-research-datasets/scin/main/LICENSE"


def download_file(client: httpx.Client, url: str, dest: Path) -> tuple[bool, str]:
    """Download a single URL to `dest` if it does not already exist."""
    if dest.exists() and dest.stat().st_size > 0:
        return True, "exists"

    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        response = client.get(url, timeout=30.0, follow_redirects=True)
        if response.status_code == 200 and response.content:
            dest.write_bytes(response.content)
            return True, "downloaded"
        return False, f"http_{response.status_code}"
    except httpx.HTTPError as exc:
        return False, f"error:{exc.__class__.__name__}"


def download_scin_head_neck(
    output_dir: Path,
    max_workers: int = 8,
    limit: int | None = None,
) -> dict[str, object]:
    """Download SCIN metadata CSVs, LICENSE, and head-or-neck facial/neck images.

    Args:
        output_dir: Directory where `scin/` raw files will be saved.
        max_workers: Number of concurrent HTTP download workers.
        limit: Optional cap on number of images (useful for quick smoke tests).

    Returns:
        Summary dictionary with download counts and missing-file details.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    with httpx.Client() as client:
        # 1. Save official LICENSE and metadata CSVs first.
        download_file(client, SCIN_LICENSE_URL, output_dir / "LICENSE.txt")
        ok_cases, status_cases = download_file(
            client, f"{SCIN_BUCKET_BASE}/dataset/scin_cases.csv", output_dir / "scin_cases.csv"
        )
        ok_labels, status_labels = download_file(
            client, f"{SCIN_BUCKET_BASE}/dataset/scin_labels.csv", output_dir / "scin_labels.csv"
        )
        if not (ok_cases and ok_labels):
            raise RuntimeError(
                f"Failed to download SCIN CSV metadata (cases={status_cases}, labels={status_labels})."
            )

    cases_df = pd.read_csv(output_dir / "scin_cases.csv")
    head_neck_df = cases_df[cases_df["body_parts_head_or_neck"] == "YES"].copy()

    # Collect all image paths (up to 3 images per case_id).
    image_tasks: list[tuple[str, str, Path]] = []
    for _, row in head_neck_df.iterrows():
        case_id = str(row["case_id"])
        for col in ["image_1_path", "image_2_path", "image_3_path"]:
            rel_path = row.get(col)
            if pd.notna(rel_path) and str(rel_path).strip():
                rel_str = str(rel_path).strip()
                dest_path = output_dir / rel_str
                image_tasks.append((case_id, rel_str, dest_path))

    if limit is not None:
        image_tasks = image_tasks[:limit]

    downloaded = 0
    already_present = 0
    failed: list[dict[str, str]] = []

    with httpx.Client(limits=httpx.Limits(max_connections=max_workers * 2)) as client:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_map = {
                pool.submit(
                    download_file,
                    client,
                    f"{SCIN_BUCKET_BASE}/{rel_str}",
                    dest_path,
                ): (case_id, rel_str)
                for case_id, rel_str, dest_path in image_tasks
            }
            for idx, future in enumerate(as_completed(future_map), start=1):
                case_id, rel_str = future_map[future]
                ok, status = future.result()
                if ok:
                    if status == "downloaded":
                        downloaded += 1
                    else:
                        already_present += 1
                else:
                    failed.append({"case_id": case_id, "path": rel_str, "reason": status})

                if idx % 200 == 0 or idx == len(image_tasks):
                    print(
                        f"SCIN download progress: {idx}/{len(image_tasks)} "
                        f"(new={downloaded}, cached={already_present}, failed={len(failed)})",
                        flush=True,
                    )

    summary = {
        "total_scin_cases": int(len(cases_df)),
        "head_or_neck_cases": int(len(head_neck_df)),
        "requested_images": int(len(image_tasks)),
        "newly_downloaded": downloaded,
        "already_cached": already_present,
        "failed_count": len(failed),
        "failed_items": failed,
    }
    (output_dir / "download_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    target_dir = project_root / "ml" / "data" / "raw" / "scin"
    limit_arg = int(sys.argv[1]) if len(sys.argv) > 1 else None
    result = download_scin_head_neck(target_dir, limit=limit_arg)
    print(json.dumps(result, indent=2))
