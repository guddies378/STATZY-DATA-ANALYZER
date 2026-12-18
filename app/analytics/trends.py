
import numpy as np
import pandas as pd

from app.analytics.statistics import detect_datetime_column


def analyze_trends(
    records,
    date_column,
    target_column,
    moving_average_window=3,
    aggregation="sum",
    comparison_periods=3,
    stable_threshold_pct=1.0
):
    """
    Perform advanced time-series trend analysis.

    Features:
    - Moving averages
    - Period-over-period growth rates
    - Trend classification
    - Consecutive period comparison

    This module uses statistical calculations and does not
    require an external AI API.
    """

    # --------------------------------------------------
    # VALIDATION
    # --------------------------------------------------

    if not records:
        raise ValueError("This dataset contains no records.")

    if (
        isinstance(moving_average_window, bool)
        or not isinstance(moving_average_window, (int, np.integer))
        or moving_average_window < 1
    ):
        raise ValueError(
            "Moving average window must be at least 1."
        )

    if (
        isinstance(comparison_periods, bool)
        or not isinstance(comparison_periods, (int, np.integer))
        or comparison_periods < 1
    ):
        raise ValueError(
            "Comparison periods must be at least 1."
        )

    if aggregation not in ("sum", "mean"):
        raise ValueError(
            "Aggregation must be either 'sum' or 'mean'."
        )

    if (
        isinstance(stable_threshold_pct, bool)
        or not isinstance(stable_threshold_pct, (int, float, np.integer, np.floating))
        or not np.isfinite(stable_threshold_pct)
        or stable_threshold_pct < 0
    ):
        raise ValueError(
            "Stable threshold cannot be negative."
        )

    df = pd.DataFrame(records)

    if date_column not in df.columns:
        raise ValueError(
            f"Date column '{date_column}' was not found."
        )

    if target_column not in df.columns:
        raise ValueError(
            f"Target column '{target_column}' was not found."
        )

    # --------------------------------------------------
    # DATE AND NUMERIC CONVERSION
    # --------------------------------------------------

    date_series = detect_datetime_column(
        date_column,
        df[date_column]
    )

    if date_series is None:
        raise ValueError(
            f"Column '{date_column}' is not a valid date column."
        )

    working_df = pd.DataFrame({
        "date": date_series,
        "value": pd.to_numeric(
            df[target_column],
            errors="coerce"
        )
    })

    working_df["value"] = working_df["value"].replace(
        [np.inf, -np.inf],
        np.nan
    )

    working_df = working_df.dropna(
        subset=["date", "value"]
    )

    if working_df.empty:
        raise ValueError(
            "No valid date and numeric values were found."
        )

    # Normalize timestamps to calendar dates.
    working_df["date"] = working_df["date"].dt.normalize()

    # --------------------------------------------------
    # GROUP RECORDS BY DATE
    # --------------------------------------------------

    grouped = (
        working_df
        .groupby("date")["value"]
    )

    if aggregation == "sum":
        grouped = grouped.sum()
    else:
        grouped = grouped.mean()

    grouped = grouped.sort_index()

    if len(grouped) < 2:
        raise ValueError(
            "At least two distinct dates are required "
            "for trend analysis."
        )

    # --------------------------------------------------
    # MOVING AVERAGE
    # --------------------------------------------------

    moving_average = grouped.rolling(
        window=moving_average_window,
        min_periods=1
    ).mean()

    # --------------------------------------------------
    # GROWTH RATE
    # --------------------------------------------------

    previous_values = grouped.shift(1)

    growth_rate = (
        (grouped - previous_values)
        / previous_values.abs()
    ) * 100

    # Percentage growth is undefined when the previous
    # observation is zero.
    growth_rate = growth_rate.replace(
        [np.inf, -np.inf],
        np.nan
    )

    # --------------------------------------------------
    # TREND CLASSIFICATION
    # --------------------------------------------------

    first_value = float(grouped.iloc[0])
    last_value = float(grouped.iloc[-1])

    difference = last_value - first_value

    if first_value != 0:
        overall_change_pct = (
            difference / abs(first_value)
        ) * 100
    else:
        overall_change_pct = None

    if overall_change_pct is None:
        trend = "undetermined"
    elif overall_change_pct > stable_threshold_pct:
        trend = "upward"
    elif overall_change_pct < -stable_threshold_pct:
        trend = "downward"
    else:
        trend = "stable"

    # --------------------------------------------------
    # PERIOD COMPARISON
    # --------------------------------------------------

    period_comparison = {
        "available": False,
        "previous_period": None,
        "latest_period": None,
        "previous_value": None,
        "latest_value": None,
        "absolute_change": None,
        "percentage_change": None,
        "direction": "insufficient_data"
    }

    if len(grouped) >= comparison_periods * 2:

        previous_period = grouped.iloc[
            -(comparison_periods * 2):-comparison_periods
        ]

        latest_period = grouped.iloc[
            -comparison_periods:
        ]

        if aggregation == "sum":
            previous_value = float(previous_period.sum())
            latest_value = float(latest_period.sum())
        else:
            previous_value = float(previous_period.mean())
            latest_value = float(latest_period.mean())

        absolute_change = latest_value - previous_value

        if previous_value != 0:
            percentage_change = (
                absolute_change / abs(previous_value)
            ) * 100
        else:
            percentage_change = None

        if percentage_change is None:
            direction = "undetermined"
        elif percentage_change > stable_threshold_pct:
            direction = "upward"
        elif percentage_change < -stable_threshold_pct:
            direction = "downward"
        else:
            direction = "stable"

        period_comparison = {
            "available": True,
            "previous_period": {
                "start": previous_period.index[0].date().isoformat(),
                "end": previous_period.index[-1].date().isoformat(),
                "observations": int(len(previous_period))
            },
            "latest_period": {
                "start": latest_period.index[0].date().isoformat(),
                "end": latest_period.index[-1].date().isoformat(),
                "observations": int(len(latest_period))
            },
            "previous_value": previous_value,
            "latest_value": latest_value,
            "absolute_change": float(absolute_change),
            "percentage_change": (
                round(float(percentage_change), 4)
                if percentage_change is not None
                else None
            ),
            "direction": direction
        }

    # --------------------------------------------------
    # HISTORICAL RESULTS
    # --------------------------------------------------

    historical_data = []

    for date in grouped.index:

        historical_data.append({
            "date": date.date().isoformat(),
            "actual": float(grouped.loc[date]),
            "moving_average": float(moving_average.loc[date]),
            "growth_rate": (
                float(growth_rate.loc[date])
                if pd.notna(growth_rate.loc[date])
                else None
            )
        })

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    return {
        "date_column": str(date_column),
        "target_column": str(target_column),
        "aggregation": aggregation,
        "moving_average_window": int(moving_average_window),
        "comparison_periods": int(comparison_periods),
        "observations": int(len(grouped)),
        "trend": trend,
        "first_value": first_value,
        "last_value": last_value,
        "absolute_change": float(difference),
        "percentage_change": (
            round(float(overall_change_pct), 4)
            if overall_change_pct is not None
            else None
        ),
        "overall_percentage_change": (
            round(float(overall_change_pct), 4)
            if overall_change_pct is not None
            else None
        ),
        "period_comparison": period_comparison,
        "historical_data": historical_data
    }
