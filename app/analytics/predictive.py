
import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression

from app.analytics.statistics import detect_datetime_column


def forecast_dataset(
    records,
    date_column,
    target_column,
    periods=7,
    aggregation="sum",
    non_negative=False
):
    """
    Forecast future numerical values using Linear Regression.

    non_negative:
        Set True for values that cannot be negative,
        such as sales, revenue, and quantity.
    """

    if not records:
        raise ValueError("The dataset contains no records.")

    if not isinstance(periods, int) or isinstance(periods, bool):
        raise ValueError("Forecast periods must be a whole number.")

    if periods < 1 or periods > 90:
        raise ValueError(
            "Forecast periods must be between 1 and 90."
        )

    if aggregation not in ["sum", "mean"]:
        raise ValueError(
            "Aggregation must be either 'sum' or 'mean'."
        )

    if not isinstance(non_negative, bool):
        raise ValueError("non_negative must be True or False.")

    df = pd.DataFrame(records)

    if date_column not in df.columns:
        raise ValueError(
            f"Date column '{date_column}' was not found."
        )

    if target_column not in df.columns:
        raise ValueError(
            f"Target column '{target_column}' was not found."
        )

    if date_column == target_column:
        raise ValueError(
            "The date column and target column must be different."
        )

    date_series = detect_datetime_column(
        date_column,
        df[date_column]
    )

    if date_series is None:
        raise ValueError(
            f"Column '{date_column}' is not recognized as a date column."
        )

    numeric_values = pd.to_numeric(
        df[target_column],
        errors="coerce"
    )

    working_df = pd.DataFrame({
        "date": date_series,
        "value": numeric_values
    })

    working_df = working_df.dropna()

    working_df = working_df[
        np.isfinite(working_df["value"])
    ]

    if working_df.empty:
        raise ValueError(
            f"Column '{target_column}' contains no usable numeric values."
        )

    working_df["date"] = working_df["date"].dt.normalize()

    if aggregation == "sum":
        grouped = (
            working_df
            .groupby("date")["value"]
            .sum()
            .sort_index()
        )
    else:
        grouped = (
            working_df
            .groupby("date")["value"]
            .mean()
            .sort_index()
        )

    if len(grouped) < 3:
        raise ValueError(
            "At least 3 distinct dates with valid numeric values "
            "are required for forecasting."
        )

    warnings = []

    if len(grouped) < 10:
        warnings.append(
            "Limited historical data: fewer than 10 distinct "
            "observations are available. Predictions may be unreliable."
        )

    first_date = grouped.index.min()

    elapsed_days = (
        grouped.index - first_date
    ).total_seconds() / 86400

    X = elapsed_days.to_numpy().reshape(-1, 1)
    y = grouped.to_numpy(dtype=float)

    model = LinearRegression()
    model.fit(X, y)

    historical_dates = grouped.index

    inferred_frequency = None

    try:
        with pd.option_context(
            "future.infer_freq_returns_offset",
            True
        ):
            inferred_offset = pd.infer_freq(
                historical_dates
            )

        if inferred_offset is not None:
            inferred_frequency = inferred_offset.freqstr

    except (ValueError, TypeError):
        pass

    if inferred_frequency:
        future_dates = pd.date_range(
            start=historical_dates[-1],
            periods=periods + 1,
            freq=inferred_frequency
        )[1:]

        frequency_method = "inferred"

    else:
        date_differences = (
            historical_dates.to_series()
            .diff()
            .dropna()
        )

        median_interval = date_differences.median()

        interval_days = max(
            1,
            int(round(
                median_interval.total_seconds() / 86400
            ))
        )

        future_dates = pd.date_range(
            start=historical_dates[-1],
            periods=periods + 1,
            freq=pd.Timedelta(days=interval_days)
        )[1:]

        frequency_method = "estimated"

    future_elapsed_days = (
        future_dates - first_date
    ).total_seconds() / 86400

    future_X = np.asarray(
        future_elapsed_days
    ).reshape(-1, 1)

    raw_predictions = model.predict(future_X)

    if not np.isfinite(raw_predictions).all():
        raise ValueError(
            "The forecasting model produced invalid predictions."
        )

    predictions = raw_predictions.copy()

    if non_negative:
        if (raw_predictions < 0).any():
            warnings.append(
                "The model produced negative raw predictions. "
                "Because non_negative=True, displayed predictions "
                "have been limited to zero. This indicates that "
                "the linear trend may not be suitable for this data."
            )

        predictions = np.maximum(predictions, 0)

    historical_results = [
        {
            "date": date.isoformat(),
            "actual": float(value)
        }
        for date, value in grouped.items()
    ]

    forecast_results = [
        {
            "date": date.isoformat(),
            "predicted": float(prediction),
            "raw_predicted": float(raw_prediction),
            "was_limited_to_zero": bool(
                non_negative and raw_prediction < 0
            )
        }
        for date, prediction, raw_prediction in zip(
            future_dates,
            predictions,
            raw_predictions
        )
    ]

    slope = float(model.coef_[0])

    if slope > 0:
        trend = "increasing"
    elif slope < 0:
        trend = "decreasing"
    else:
        trend = "stable"

    return {
        "target_column": target_column,
        "date_column": date_column,
        "aggregation": aggregation,
        "model": "Linear Regression",
        "trend": trend,
        "slope_per_day": slope,
        "training_points": int(len(grouped)),
        "forecast_periods": periods,
        "frequency_method": frequency_method,
        "non_negative": non_negative,
        "warnings": warnings,
        "historical_data": historical_results,
        "forecast": forecast_results
    }
