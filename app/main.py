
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
from app.upload import upload_dataset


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


@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        content = await file.read()

        result = upload_dataset(
            db,
            content,
            file.filename
        )

        return result

    except (ValueError, UnicodeDecodeError) as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        import traceback

        db.rollback()

        print("\n========== STATZY UPLOAD ERROR ==========")
        traceback.print_exc()
        print("=========================================\n")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during upload."
        )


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
