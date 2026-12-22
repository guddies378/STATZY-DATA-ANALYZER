import os

import pandas as pd
import numpy as np

from sqlalchemy.orm import Session

from app.models import Dataset, DataRecord
from app.analytics.analyzer import read_dataset


def get_max_upload_size():
    """Return the configured maximum upload size in bytes."""

    try:
        size_mb = int(
            os.getenv("STATZY_MAX_UPLOAD_SIZE_MB", "25")
        )
    except (TypeError, ValueError):
        size_mb = 25

    if size_mb < 1:
        size_mb = 25

    return size_mb * 1024 * 1024


MAX_UPLOAD_SIZE_BYTES = get_max_upload_size()


def validate_upload(file_content, filename):
    """Validate uploaded file size and filename."""

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("A valid filename is required.")

    filename = filename.strip()

    if (
        "/" in filename
        or "\\" in filename
        or any(ord(character) < 32 for character in filename)
    ):
        raise ValueError("Invalid filename.")

    if filename in {".", ".."}:
        raise ValueError("Invalid filename.")

    if not isinstance(file_content, bytes):
        raise ValueError("Invalid file content.")

    if len(file_content) > MAX_UPLOAD_SIZE_BYTES:
        max_size_mb = MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
        raise ValueError(
            f"File exceeds the maximum upload size of {max_size_mb} MB."
        )

    extension = filename.rsplit(".", 1)[-1].lower()

    if extension not in {"csv", "xlsx", "xls"}:
        raise ValueError(
            "Unsupported file format. Upload CSV or Excel."
        )


def make_json_safe(value):
    if isinstance(value, (list, dict, tuple)):
        return str(value)

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        return None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if isinstance(value, (np.integer,)):
        return int(value)

    if isinstance(value, (np.floating,)):
        return float(value)

    if isinstance(value, (np.bool_,)):
        return bool(value)

    if isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


def upload_dataset(db: Session, file_content, filename):
    validate_upload(file_content, filename)

    df = read_dataset(file_content, filename)

    # Generate a unique dataset name.
    original_name = filename
    name = original_name
    counter = 1

    while db.query(Dataset).filter(
        Dataset.name == name
    ).first():
        stem, separator, extension = original_name.rpartition(".")

        if separator:
            name = f"{stem} ({counter}).{extension}"
        else:
            name = f"{original_name} ({counter})"

        counter += 1

    dataset = Dataset(
        name=name,
        description=f"Uploaded dataset with {len(df)} records",
        filename=filename
    )

    db.add(dataset)
    db.flush()

    records = df.to_dict(orient="records")

    for record in records:
        safe_record = {
            key: make_json_safe(value)
            for key, value in record.items()
        }

        db.add(
            DataRecord(
                dataset_id=dataset.id,
                record_data=safe_record
            )
        )

    db.commit()
    db.refresh(dataset)

    return {
        "message": "Dataset uploaded successfully!",
        "dataset_id": dataset.id,
        "dataset_name": dataset.name,
        "filename": filename,
        "total_records": len(df),
        "columns": list(df.columns)
    }
