
import pytest

from app.upload import (
    validate_upload,
    MAX_UPLOAD_SIZE_BYTES
)


def test_valid_csv_upload():
    validate_upload(
        b"name,sales\nLaptop,100",
        "sales.csv"
    )


def test_valid_excel_extension():
    validate_upload(
        b"sample content",
        "sales.xlsx"
    )


def test_unsupported_file_extension():
    with pytest.raises(
        ValueError,
        match="Unsupported file format"
    ):
        validate_upload(
            b"sample content",
            "sales.txt"
        )


def test_empty_filename():
    with pytest.raises(
        ValueError,
        match="valid filename"
    ):
        validate_upload(
            b"name,sales\nLaptop,100",
            ""
        )


def test_filename_with_directory_path():
    with pytest.raises(
        ValueError,
        match="Invalid filename"
    ):
        validate_upload(
            b"name,sales\nLaptop,100",
            "../sales.csv"
        )


def test_non_byte_file_content():
    with pytest.raises(
        ValueError,
        match="Invalid file content"
    ):
        validate_upload(
            "name,sales",
            "sales.csv"
        )


def test_upload_exceeding_maximum_size():
    oversized_content = b"x" * (
        MAX_UPLOAD_SIZE_BYTES + 1
    )

    with pytest.raises(
        ValueError,
        match="maximum upload size"
    ):
        validate_upload(
            oversized_content,
            "large.csv"
        )


def test_upload_at_maximum_size():
    content = b"x" * MAX_UPLOAD_SIZE_BYTES

    validate_upload(
        content,
        "maximum.csv"
    )
