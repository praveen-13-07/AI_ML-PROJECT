"""Structured dataset inventory and license verification registry for DermaAI.

This module serves as a single source of truth for dataset metadata, licensing
terms, permitted download status, and compatibility notes.
"""

from dataclasses import asdict, dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class DatasetRecord:
    """Metadata describing an investigated skin dataset."""

    key: str
    name: str
    source_url: str
    image_count_note: str
    classes_or_labels: list[str]
    annotation_type: str
    license_name: str
    requires_auth: bool
    permitted_for_auto_download: bool
    cosmetic_facial_suitability: str
    notes: str


DATASET_INVENTORY: list[DatasetRecord] = [
    DatasetRecord(
        key="kaggle_skin_issues_v2",
        name="Kaggle Skin Issues Dataset (Version 2 - Balanced)",
        source_url="https://www.kaggle.com/datasets/ahmedismaiil/skin-issues-version-2-dataset-balanced",
        image_count_note="9,770 images (~435 MB): Acne (2,060), Blackheads (1,970), Dark Spots (2,126), Pores (1,632), Wrinkles (1,982)",
        classes_or_labels=["Acne", "Blackheads", "Dark Spots", "Pores", "Wrinkles"],
        annotation_type="Directory/folder class labels",
        license_name="Unknown (Kaggle API reports licenseName='Unknown')",
        requires_auth=True,
        permitted_for_auto_download=False,
        cosmetic_facial_suitability="Direct cosmetic categories; pending user license verification & manual download",
        notes=(
            "Requires Kaggle authentication and manual license verification before use. "
            "If downloaded by the user, place extracted folders under ml/data/raw/kaggle_skin_issues/."
        ),
    ),
    DatasetRecord(
        key="google_scin_head_neck",
        name="Google SCIN (Skin Condition Image Network) - Head/Neck Subset",
        source_url="https://huggingface.co/datasets/google/scin",
        image_count_note="5,033 total cases; 737 head-or-neck cases (1,581 image paths)",
        classes_or_labels=[
            "textures_raised_or_bumpy",
            "textures_flat",
            "textures_rough_or_flaky",
            "textures_fluid_filled",
            "condition_symptoms_darkening",
            "weighted_skin_condition_label (clinical conditions)",
            "fitzpatrick_skin_type / monk_skin_tone_label_us",
        ],
        annotation_type="Case CSV + dermatologist weighted condition labels + case_id contributor grouping",
        license_name="SCIN Data Use Public License",
        requires_auth=False,
        permitted_for_auto_download=True,
        cosmetic_facial_suitability=(
            "Suitable for facial texture/bumpiness, darkening/pigmentation symptoms, and "
            "skin-tone fairness evaluation; does NOT label pores, blackheads, or wrinkles."
        ),
        notes=(
            "Open access via dx-scin-public-data GCS bucket and Hugging Face google/scin. "
            "Re-identification of contributors is strictly prohibited."
        ),
    ),
    DatasetRecord(
        key="fitzpatrick17k",
        name="Fitzpatrick17k",
        source_url="https://github.com/mattgroh/fitzpatrick17k",
        image_count_note="16,577 metadata rows across 114 clinical skin conditions",
        classes_or_labels=["114 clinical dermatology conditions", "fitzpatrick_scale (1-6)"],
        annotation_type="CSV metadata with external image URLs (DermaAmin & Atlas Dermatologico)",
        license_name="CC BY-NC-SA 3.0",
        requires_auth=False,
        permitted_for_auto_download=False,
        cosmetic_facial_suitability="Fairness & clinical dermatology reference only (external URLs, NC-SA license)",
        notes="Metadata CSV inspected; external image URLs are not bundled and many target clinical lesions.",
    ),
    DatasetRecord(
        key="ham10000",
        name="HAM10000 (ISIC Archive)",
        source_url="https://challenge.isic-archive.com/data/",
        image_count_note="10,015 dermatoscopic images (8,838 distinct lesions)",
        classes_or_labels=["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"],
        annotation_type="Lesion-level diagnostic CSV + dermatoscopic images",
        license_name="CC BY-NC 4.0",
        requires_auth=False,
        permitted_for_auto_download=False,
        cosmetic_facial_suitability="Not suitable for cosmetic facial skincare (dermatoscopic lesion research only)",
        notes="Kept strictly separate from facial cosmetic modeling per project guidelines.",
    ),
]


def export_inventory_json(output_path: Path) -> Path:
    """Write the dataset inventory to a formatted JSON file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(record) for record in DATASET_INVENTORY]
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    target = project_root / "ml" / "data" / "dataset_inventory.json"
    export_inventory_json(target)
    print(f"Exported dataset inventory to: {target}")
