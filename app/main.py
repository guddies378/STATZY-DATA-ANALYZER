
from typing import Literal

from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
import pandas as pd

from app.models import Dataset, DataRecord
from app.analytics.statistics import analyze_dataset
from app.analytics.insights import generate_insights
from app.analytics.predictive import forecast_dataset

from app.analytics.visualization import (
    create_bar_chart,
    create_histogram,
    create_line_chart,
    create_correlation_heatmap
)

from app.database.connection import get_db
from app.upload import upload_dataset, MAX_UPLOAD_SIZE_BYTES
from app.logging_config import configure_logging


logger = configure_logging("api")


app = FastAPI(
    title="STATZY DATA ANALYZER",
    description="AI-powered data analytics platform",
    version="1.0.0"
)


class ForecastRequest(BaseModel):
    date_column: str
    target_column: str
    periods: int = Field(default=7, ge=1, le=90)
    aggregation: Literal["sum", "mean"] = "sum"
    non_negative: bool = False


@app.get("/")
def home():
    return {
        "application": "STATZY DATA ANALYZER",
        "status": "running",
        "message": "Welcome to Statzy!"
    }


@app.get("/datasets")
def list_datasets(db: Session = Depends(get_db)):
    datasets = db.query(Dataset).order_by(Dataset.id.desc()).all()

    return {
        "total": len(datasets),
        "datasets": [
            {
                "id": dataset.id,
                "name": dataset.name,
                "description": dataset.description,
                "filename": dataset.filename,
                "created_at": (
                    dataset.created_at.isoformat()
                    if dataset.created_at else None
                )
            }
            for dataset in datasets
        ]
    }


@app.delete("/datasets/{dataset_id}")
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()

    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    try:
        db.query(DataRecord).filter(
            DataRecord.dataset_id == dataset_id
        ).delete(synchronize_session=False)
        db.delete(dataset)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Unexpected error while deleting dataset")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while deleting the dataset."
        )

    return {
        "message": "Dataset deleted successfully!",
        "dataset_id": dataset_id
    }



@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        content = bytearray()

        while True:
            chunk = await file.read(1024 * 1024)

            if not chunk:
                break

            content.extend(chunk)

            if len(content) > MAX_UPLOAD_SIZE_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail=(
                        "File exceeds the maximum upload size of "
                        f"{MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB."
                    )
                )

        result = upload_dataset(
            db,
            bytes(content),
            file.filename
        )

        return result

    except HTTPException:
        db.rollback()
        raise

    except (ValueError, UnicodeDecodeError) as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        db.rollback()

        logger.exception("Unexpected error during dataset upload")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during upload."
        )

    finally:
        await file.close()



def get_dataset_dataframe(dataset_id: int, db: Session):
    """Retrieve dataset records and convert them into a DataFrame."""

    dataset = db.query(Dataset).filter(
        Dataset.id == dataset_id
    ).first()

    if not dataset:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    records = db.query(DataRecord).filter(
        DataRecord.dataset_id == dataset_id
    ).all()

    data = [
        record.record_data
        for record in records
    ]

    if not data:
        raise HTTPException(
            status_code=400,
            detail="This dataset contains no records."
        )

    return dataset, pd.DataFrame(data)


@app.get("/datasets/{dataset_id}/statistics")
def get_dataset_statistics(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    dataset, df = get_dataset_dataframe(dataset_id, db)

    try:
        statistics = analyze_dataset(
            df.to_dict(orient="records")
        )

        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.name,
            "statistics": statistics
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing the dataset."
        )


@app.get("/datasets/{dataset_id}/insights")
def get_dataset_insights(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    dataset, df = get_dataset_dataframe(dataset_id, db)

    try:
        result = generate_insights(
            df.to_dict(orient="records")
        )

        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.name,
            "summary": result["summary"],
            "insights": result["insights"]
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing the dataset."
        )


@app.post("/datasets/{dataset_id}/forecast")
def get_dataset_forecast(
    dataset_id: int,
    request: ForecastRequest,
    db: Session = Depends(get_db)
):
    dataset, df = get_dataset_dataframe(dataset_id, db)

    try:
        result = forecast_dataset(
            records=df.to_dict(orient="records"),
            date_column=request.date_column,
            target_column=request.target_column,
            periods=request.periods,
            aggregation=request.aggregation,
            non_negative=request.non_negative
        )

        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.name,
            "forecast": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing the dataset."
        )


@app.get(
    "/datasets/{dataset_id}/charts/bar",
    response_class=HTMLResponse
)
def get_bar_chart(
    dataset_id: int,
    category_column: str,
    value_column: str = None,
    db: Session = Depends(get_db)
):
    dataset, df = get_dataset_dataframe(dataset_id, db)

    try:
        fig = create_bar_chart(
            df,
            category_column,
            value_column
        )

        return HTMLResponse(
            content=fig.to_html(full_html=True, include_plotlyjs=True)
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while generating the chart."
        )


@app.get(
    "/datasets/{dataset_id}/charts/histogram",
    response_class=HTMLResponse
)
def get_histogram(
    dataset_id: int,
    column: str,
    db: Session = Depends(get_db)
):
    dataset, df = get_dataset_dataframe(dataset_id, db)

    try:
        fig = create_histogram(df, column)

        return HTMLResponse(
            content=fig.to_html(full_html=True, include_plotlyjs=True)
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while generating the chart."
        )


@app.get(
    "/datasets/{dataset_id}/charts/line",
    response_class=HTMLResponse
)
def get_line_chart(
    dataset_id: int,
    date_column: str,
    value_column: str,
    db: Session = Depends(get_db)
):
    dataset, df = get_dataset_dataframe(dataset_id, db)

    try:
        fig = create_line_chart(
            df,
            date_column,
            value_column
        )

        return HTMLResponse(
            content=fig.to_html(full_html=True, include_plotlyjs=True)
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while generating the chart."
        )


@app.get(
    "/datasets/{dataset_id}/charts/correlation",
    response_class=HTMLResponse
)
def get_correlation_heatmap(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    dataset, df = get_dataset_dataframe(dataset_id, db)

    try:
        fig = create_correlation_heatmap(df)

        return HTMLResponse(
            content=fig.to_html(full_html=True, include_plotlyjs=True)
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while generating the chart."
        )  
