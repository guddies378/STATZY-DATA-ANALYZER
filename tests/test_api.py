from io import BytesIO

import pandas as pd

def test_api_health_check(client):
    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["application"] == "STATZY DATA ANALYZER"
    assert data["status"] == "running"
    assert data["message"] == "Welcome to Statzy!"

def test_statistics_missing_dataset(client):
    response = client.get("/datasets/99999/statistics")

    assert response.status_code == 404
    assert response.json()["detail"] == "Dataset not found."


from app.models import Dataset


def test_statistics_empty_dataset(client, test_db):
    dataset = Dataset(
        name="empty_test_dataset",
        description="Dataset for API testing",
        filename="empty_test.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    response = client.get(
        f"/datasets/{dataset.id}/statistics"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "This dataset contains no records."

from app.models import DataRecord


def test_statistics_success(client, test_db):
    dataset = Dataset(
        name="statistics_test_dataset",
        description="Dataset for statistics API testing",
        filename="statistics_test.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    records = [
        {"product": "Laptop", "sales": 100},
        {"product": "Mouse", "sales": 200},
        {"product": "Keyboard", "sales": 300}
    ]

    for record in records:
        test_db.add(
            DataRecord(
                dataset_id=dataset.id,
                record_data=record
            )
        )

    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/statistics"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["dataset_id"] == dataset.id
    assert data["dataset_name"] == "statistics_test_dataset"

    statistics = data["statistics"]

    assert statistics["total_records"] == 3
    assert statistics["total_columns"] == 2
    assert statistics["columns"]["sales"]["mean"] == 200
    assert statistics["columns"]["sales"]["minimum"] == 100
    assert statistics["columns"]["sales"]["maximum"] == 300

def test_insights_success(client, test_db):
    dataset = Dataset(
        name="insights_test_dataset",
        description="Dataset for insights API testing",
        filename="insights_test.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    records = [
        {
            "date": "2026-01-01",
            "sales": 100,
            "quantity": 10
        },
        {
            "date": "2026-01-02",
            "sales": 200,
            "quantity": 20
        },
        {
            "date": "2026-01-03",
            "sales": 300,
            "quantity": 30
        }
    ]

    for record in records:
        test_db.add(
            DataRecord(
                dataset_id=dataset.id,
                record_data=record
            )
        )

    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/insights"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["dataset_id"] == dataset.id
    assert data["dataset_name"] == "insights_test_dataset"

    summary = data["summary"]

    assert summary["total_insights"] == 3
    assert summary["trend_insights"] == 2
    assert summary["correlation_insights"] == 1

    assert len(data["insights"]) == 3

    categories = [
        insight["category"]
        for insight in data["insights"]
    ]

    assert categories.count("trend") == 2
    assert categories.count("correlation") == 1

    for insight in data["insights"]:
        assert insight["severity"] == "info"

def test_forecast_success(client, test_db):
    dataset = Dataset(
        name="forecast_test_dataset",
        description="Dataset for forecast API testing",
        filename="forecast_test.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    records = [
        {"date": "2026-01-01", "sales": 100},
        {"date": "2026-01-02", "sales": 200},
        {"date": "2026-01-03", "sales": 300}
    ]

    for record in records:
        test_db.add(
            DataRecord(
                dataset_id=dataset.id,
                record_data=record
            )
        )

    test_db.commit()

    response = client.post(
        f"/datasets/{dataset.id}/forecast",
        json={
            "date_column": "date",
            "target_column": "sales",
            "periods": 2,
            "aggregation": "sum",
            "non_negative": True
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["dataset_id"] == dataset.id
    assert data["dataset_name"] == "forecast_test_dataset"

    forecast = data["forecast"]

    assert forecast["model"] == "Linear Regression"
    assert forecast["trend"] == "increasing"
    assert forecast["training_points"] == 3
    assert forecast["forecast_periods"] == 2
    assert forecast["non_negative"] is True

    assert len(forecast["historical_data"]) == 3
    assert len(forecast["forecast"]) == 2

    for prediction in forecast["forecast"]:
        assert "date" in prediction
        assert "predicted" in prediction
        assert prediction["predicted"] >= 0

def test_forecast_invalid_periods(client, test_db):
    dataset = Dataset(
        name="invalid_forecast_test",
        filename="invalid_forecast.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    response = client.post(
        f"/datasets/{dataset.id}/forecast",
        json={
            "date_column": "date",
            "target_column": "sales",
            "periods": 100,
            "aggregation": "sum",
            "non_negative": True
        }
    )

    assert response.status_code == 422

def test_bar_chart_success(client, test_db):
    dataset = Dataset(
        name="bar_chart_test",
        filename="bar_chart.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    records = [
        {"product": "Laptop", "sales": 100},
        {"product": "Mouse", "sales": 200},
        {"product": "Keyboard", "sales": 300}
    ]

    for record in records:
        test_db.add(
            DataRecord(
                dataset_id=dataset.id,
                record_data=record
            )
        )

    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/charts/bar",
        params={
            "category_column": "product",
            "value_column": "sales"
        }
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "plotly" in response.text.lower()


def test_bar_chart_invalid_column(client, test_db):
    dataset = Dataset(
        name="invalid_bar_chart_test",
        filename="invalid_bar.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    test_db.add(
        DataRecord(
            dataset_id=dataset.id,
            record_data={"product": "Laptop", "sales": 100}
        )
    )
    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/charts/bar",
        params={"category_column": "unknown"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Category column not found."


def test_histogram_success(client, test_db):
    dataset = Dataset(
        name="histogram_test",
        filename="histogram.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    records = [
        {"sales": 100},
        {"sales": 200},
        {"sales": 300}
    ]

    for record in records:
        test_db.add(
            DataRecord(
                dataset_id=dataset.id,
                record_data=record
            )
        )

    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/charts/histogram",
        params={"column": "sales"}
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "plotly" in response.text.lower()


def test_histogram_invalid_column(client, test_db):
    dataset = Dataset(
        name="invalid_histogram_test",
        filename="invalid_histogram.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    test_db.add(
        DataRecord(
            dataset_id=dataset.id,
            record_data={"product": "Laptop"}
        )
    )
    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/charts/histogram",
        params={"column": "product"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Histogram requires a numeric column."
    )


def test_line_chart_success(client, test_db):
    dataset = Dataset(
        name="line_chart_test",
        filename="line_chart.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    records = [
        {"date": "2026-01-01", "sales": 100},
        {"date": "2026-01-02", "sales": 200},
        {"date": "2026-01-03", "sales": 300}
    ]

    for record in records:
        test_db.add(
            DataRecord(
                dataset_id=dataset.id,
                record_data=record
            )
        )

    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/charts/line",
        params={
            "date_column": "date",
            "value_column": "sales"
        }
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "plotly" in response.text.lower()


def test_line_chart_invalid_data(client, test_db):
    dataset = Dataset(
        name="invalid_line_chart_test",
        filename="invalid_line.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    test_db.add(
        DataRecord(
            dataset_id=dataset.id,
            record_data={
                "date": "invalid",
                "sales": "unknown"
            }
        )
    )
    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/charts/line",
        params={
            "date_column": "date",
            "value_column": "sales"
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "No valid date and numeric values available."
    )


def test_correlation_chart_success(client, test_db):
    dataset = Dataset(
        name="correlation_chart_test",
        filename="correlation.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    records = [
        {"sales": 100, "quantity": 10},
        {"sales": 200, "quantity": 20},
        {"sales": 300, "quantity": 30}
    ]

    for record in records:
        test_db.add(
            DataRecord(
                dataset_id=dataset.id,
                record_data=record
            )
        )

    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/charts/correlation"
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "plotly" in response.text.lower()


def test_correlation_chart_insufficient_columns(client, test_db):
    dataset = Dataset(
        name="invalid_correlation_test",
        filename="invalid_correlation.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    test_db.add(
        DataRecord(
            dataset_id=dataset.id,
            record_data={"sales": 100}
        )
    )
    test_db.commit()

    response = client.get(
        f"/datasets/{dataset.id}/charts/correlation"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "At least two numeric columns are required."
    )

def test_csv_upload_success(client):
    csv_content = (
        "product,sales,quantity\n"
        "Laptop,45000,2\n"
        "Mouse,1500,5\n"
        "Keyboard,3000,3\n"
    ).encode("utf-8")

    response = client.post(
        "/upload",
        files={
            "file": (
                "upload_test.csv",
                csv_content,
                "text/csv"
            )
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Dataset uploaded successfully!"
    assert data["dataset_name"] == "upload_test.csv"
    assert data["filename"] == "upload_test.csv"
    assert data["total_records"] == 3
    assert data["columns"] == [
        "product",
        "sales",
        "quantity"
    ]


def test_excel_upload_success(client):
    buffer = BytesIO()

    df = pd.DataFrame({
        "product": ["Laptop", "Mouse"],
        "sales": [45000, 1500]
    })

    df.to_excel(buffer, index=False)

    response = client.post(
        "/upload",
        files={
            "file": (
                "upload_test.xlsx",
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Dataset uploaded successfully!"
    assert data["filename"] == "upload_test.xlsx"
    assert data["total_records"] == 2
    assert data["columns"] == ["product", "sales"]


def test_unsupported_file_upload(client):
    response = client.post(
        "/upload",
        files={
            "file": (
                "document.txt",
                b"Some text content",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Unsupported file format. Upload CSV or Excel."
    )


def test_empty_csv_upload(client):
    response = client.post(
        "/upload",
        files={
            "file": (
                "empty.csv",
                b"",
                "text/csv"
            )
        }
    )

    assert response.status_code == 400


def test_duplicate_filename_upload(client):
    csv_content = (
        "product,sales\n"
        "Laptop,45000\n"
        "Mouse,1500\n"
    ).encode("utf-8")

    first_response = client.post(
        "/upload",
        files={
            "file": (
                "duplicate.csv",
                csv_content,
                "text/csv"
            )
        }
    )

    second_response = client.post(
        "/upload",
        files={
            "file": (
                "duplicate.csv",
                csv_content,
                "text/csv"
            )
        }
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["dataset_name"] == "duplicate.csv"
    assert second_data["dataset_name"] == "duplicate (1).csv"

    assert first_data["dataset_id"] != second_data["dataset_id"]


def test_invalid_csv_upload(client):
    response = client.post(
        "/upload",
        files={
            "file": (
                "invalid.csv",
                b'\xff\xfe\xfa\xfb',
                "text/csv"
            )
        }
    )

    assert response.status_code == 400


def test_failed_upload_does_not_create_dataset(client, test_db):
    initial_count = test_db.query(Dataset).count()

    response = client.post(
        "/upload",
        files={
            "file": (
                "invalid.txt",
                b"Invalid file content",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
    assert test_db.query(Dataset).count() == initial_count


def test_failed_upload_does_not_create_records(client, test_db):
    initial_dataset_count = test_db.query(Dataset).count()
    initial_record_count = test_db.query(DataRecord).count()

    response = client.post(
        "/upload",
        files={
            "file": (
                "invalid.csv",
                b"\xff\xfe\xfa\xfb",
                "text/csv"
            )
        }
    )

    assert response.status_code == 400
    assert test_db.query(Dataset).count() == initial_dataset_count
    assert test_db.query(DataRecord).count() == initial_record_count


def test_oversized_upload_returns_413(client, monkeypatch):
    monkeypatch.setattr(
        "app.main.MAX_UPLOAD_SIZE_BYTES",
        10
    )

    response = client.post(
        "/upload",
        files={
            "file": (
                "large.csv",
                b"x" * 11,
                "text/csv"
            )
        }
    )

    assert response.status_code == 413
    assert "maximum upload size" in response.json()["detail"]


def test_oversized_upload_does_not_create_dataset(
    client,
    test_db,
    monkeypatch
):
    monkeypatch.setattr(
        "app.main.MAX_UPLOAD_SIZE_BYTES",
        10
    )

    initial_dataset_count = test_db.query(Dataset).count()
    initial_record_count = test_db.query(DataRecord).count()

    response = client.post(
        "/upload",
        files={
            "file": (
                "large.csv",
                b"x" * 11,
                "text/csv"
            )
        }
    )

    assert response.status_code == 413
    assert test_db.query(Dataset).count() == initial_dataset_count
    assert test_db.query(DataRecord).count() == initial_record_count



def test_list_datasets(client, test_db):
    test_db.add(Dataset(
        name="list_test",
        filename="list_test.csv"
    ))
    test_db.commit()

    response = client.get("/datasets")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(
        dataset["name"] == "list_test"
        for dataset in data["datasets"]
    )


def test_delete_dataset_removes_records(client, test_db):
    dataset = Dataset(
        name="delete_test",
        filename="delete_test.csv"
    )
    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)
    test_db.add(DataRecord(
        dataset_id=dataset.id,
        record_data={"sales": 100}
    ))
    test_db.commit()

    response = client.delete(f"/datasets/{dataset.id}")

    assert response.status_code == 200
    assert response.json()["dataset_id"] == dataset.id
    assert test_db.query(Dataset).filter(
        Dataset.id == dataset.id
    ).first() is None
    assert test_db.query(DataRecord).filter(
        DataRecord.dataset_id == dataset.id
    ).count() == 0


def test_delete_missing_dataset(client):
    response = client.delete("/datasets/99999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Dataset not found."

def test_statistics_handles_unexpected_error(
    client,
    test_db,
    monkeypatch
):
    dataset = Dataset(
        name="unexpected_error_test",
        filename="unexpected_error.csv"
    )

    test_db.add(dataset)
    test_db.commit()
    test_db.refresh(dataset)

    test_db.add(
        DataRecord(
            dataset_id=dataset.id,
            record_data={"sales": 100}
        )
    )
    test_db.commit()

    def simulate_unexpected_error(records):
        raise RuntimeError("Internal test error")

    monkeypatch.setattr(
        "app.main.analyze_dataset",
        simulate_unexpected_error
    )

    response = client.get(
        f"/datasets/{dataset.id}/statistics"
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "An unexpected error occurred while processing the dataset."
    )