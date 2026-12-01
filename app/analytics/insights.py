
import pandas as pd

from app.analytics.statistics import detect_datetime_column


def detect_numeric_columns(df):
    """Identify columns containing numeric values."""

    numeric_columns = []

    for column in df.columns:
        series = df[column].dropna()

        if series.empty:
            continue

        numeric_series = pd.to_numeric(
            series,
            errors="coerce"
        )

        if numeric_series.notna().all():
            numeric_columns.append(column)

    return numeric_columns


def detect_outliers(df, numeric_columns):
    """Detect outliers using the IQR method."""

    insights = []

    for column in numeric_columns:
        values = pd.to_numeric(
            df[column],
            errors="coerce"
        ).dropna()

        if len(values) < 4:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        if iqr == 0:
            continue

        lower_bound = q1 - (1.5 * iqr)
        upper_bound = q3 + (1.5 * iqr)

        outliers = values[
            (values < lower_bound) |
            (values > upper_bound)
        ]

        if not outliers.empty:
            percentage = (
                len(outliers) / len(values)
            ) * 100

            examples = [
                float(value)
                for value in outliers.head(5).tolist()
            ]

            insights.append({
                "category": "outlier",
                "severity": "warning",
                "title": f"Unusual values detected in {column}",
                "description": (
                    f"{len(outliers)} unusual values were found "
                    f"in '{column}', representing "
                    f"{percentage:.2f}% of its numeric values."
                ),
                "column": str(column),
                "details": {
                    "outlier_count": int(len(outliers)),
                    "percentage": round(float(percentage), 2),
                    "lower_bound": float(lower_bound),
                    "upper_bound": float(upper_bound),
                    "examples": examples
                }
            })

    return insights


def detect_trends(df, numeric_columns):
    """Detect increases or decreases over time."""

    insights = []

    datetime_columns = []

    for column in df.columns:
        date_series = detect_datetime_column(
            column,
            df[column]
        )

        if date_series is not None:
            datetime_columns.append(
                (column, date_series)
            )

    for date_column, date_series in datetime_columns:

        for numeric_column in numeric_columns:

            working_df = pd.DataFrame({
                "date": date_series,
                "value": pd.to_numeric(
                    df[numeric_column],
                    errors="coerce"
                )
            })

            working_df = working_df.dropna()

            if len(working_df) < 3:
                continue

            # Group multiple records from the same date.
            grouped = (
                working_df
                .groupby("date")["value"]
                .mean()
                .sort_index()
            )

            if len(grouped) < 3:
                continue

            first_value = float(grouped.iloc[0])
            last_value = float(grouped.iloc[-1])

            difference = last_value - first_value

            if difference > 0:
                direction = "increasing"
            elif difference < 0:
                direction = "decreasing"
            else:
                direction = "stable"

            if first_value != 0:
                percentage_change = (
                    difference / abs(first_value)
                ) * 100
            else:
                percentage_change = None

            if direction == "stable":
                continue

            change_description = (
                f"{percentage_change:.2f}%"
                if percentage_change is not None
                else "percentage change unavailable because the starting value is zero"
            )

            insights.append({
                "category": "trend",
                "severity": "info",
                "title": (
                    f"{numeric_column} is {direction}"
                ),
                "description": (
                    f"'{numeric_column}' changed from "
                    f"{first_value:.2f} to {last_value:.2f} "
                    f"between the earliest and latest dates "
                    f"in '{date_column}'. The change is "
                    f"{change_description}."
                ),
                "column": str(numeric_column),
                "details": {
                    "date_column": str(date_column),
                    "first_value": first_value,
                    "last_value": last_value,
                    "direction": direction,
                    "percentage_change": (
                        round(float(percentage_change), 2)
                        if percentage_change is not None
                        else None
                    ),
                    "observations": int(len(grouped))
                }
            })

    return insights


def explain_correlations(df, numeric_columns):
    """Explain strong relationships between numeric columns."""

    insights = []

    if len(numeric_columns) < 2:
        return insights

    numeric_df = df[numeric_columns].apply(
        pd.to_numeric,
        errors="coerce"
    )

    correlation_df = numeric_df.corr()

    for i, column_a in enumerate(numeric_columns):

        for column_b in numeric_columns[i + 1:]:

            correlation = correlation_df.loc[
                column_a,
                column_b
            ]

            if pd.isna(correlation):
                continue

            correlation = float(correlation)

            if abs(correlation) < 0.70:
                continue

            if correlation > 0:
                relationship = "positive"
                explanation = (
                    "The two variables tend to increase "
                    "or decrease together."
                )
            else:
                relationship = "negative"
                explanation = (
                    "When one variable increases, the other "
                    "tends to decrease."
                )

            insights.append({
                "category": "correlation",
                "severity": "info",
                "title": (
                    f"Strong {relationship} relationship detected"
                ),
                "description": (
                    f"'{column_a}' and '{column_b}' have a "
                    f"correlation of {correlation:.2f}. "
                    f"{explanation} This relationship does not "
                    f"necessarily mean one variable causes the other."
                ),
                "column": str(column_a),
                "details": {
                    "column_a": str(column_a),
                    "column_b": str(column_b),
                    "correlation": round(correlation, 4),
                    "relationship": relationship
                }
            })

    return insights


def detect_data_quality_issues(df):
    """Identify missing values and duplicate records."""

    insights = []

    total_records = len(df)

    for column in df.columns:
        missing_count = int(df[column].isna().sum())

        if missing_count > 0:
            percentage = (
                missing_count / total_records
            ) * 100

            insights.append({
                "category": "data_quality",
                "severity": "warning",
                "title": f"Missing values in {column}",
                "description": (
                    f"Column '{column}' contains "
                    f"{missing_count} missing values "
                    f"({percentage:.2f}% of records)."
                ),
                "column": str(column),
                "details": {
                    "missing_count": missing_count,
                    "percentage": round(float(percentage), 2)
                }
            })

    duplicate_count = int(df.duplicated().sum())

    if duplicate_count > 0:
        percentage = (
            duplicate_count / total_records
        ) * 100

        insights.append({
            "category": "data_quality",
            "severity": "warning",
            "title": "Duplicate records detected",
            "description": (
                f"The dataset contains {duplicate_count} "
                f"duplicate records "
                f"({percentage:.2f}% of all records)."
            ),
            "column": None,
            "details": {
                "duplicate_count": duplicate_count,
                "percentage": round(float(percentage), 2)
            }
        })

    return insights


def generate_insights(records):
    """
    Generate automated insights from dataset records.

    This engine uses statistical methods and does not
    require an external AI API.
    """

    if not records:
        raise ValueError(
            "Cannot generate insights from an empty dataset."
        )

    df = pd.DataFrame(records)

    if df.empty or len(df.columns) == 0:
        raise ValueError(
            "The dataset does not contain usable columns."
        )

    numeric_columns = detect_numeric_columns(df)

    insights = []

    # 1. Data quality
    insights.extend(
        detect_data_quality_issues(df)
    )

    # 2. Outliers
    insights.extend(
        detect_outliers(df, numeric_columns)
    )

    # 3. Trends
    insights.extend(
        detect_trends(df, numeric_columns)
    )

    # 4. Correlations
    insights.extend(
        explain_correlations(df, numeric_columns)
    )

    # Summary
    summary = {
        "total_insights": len(insights),
        "outlier_insights": sum(
            item["category"] == "outlier"
            for item in insights
        ),
        "trend_insights": sum(
            item["category"] == "trend"
            for item in insights
        ),
        "correlation_insights": sum(
            item["category"] == "correlation"
            for item in insights
        ),
        "data_quality_insights": sum(
            item["category"] == "data_quality"
            for item in insights
        )
    }

    return {
        "summary": summary,
        "insights": insights
    }
