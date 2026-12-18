
from app.analytics.insights import generate_insights
from app.analytics.cleaning import inspect_data_quality


def _build_finding(insight):
    """Convert an automated insight into a readable explanation."""

    category = insight.get("category", "general")
    title = insight.get("title", "Finding")
    description = insight.get("description", "")
    details = insight.get("details", {})

    if category == "trend":
        direction = details.get("direction")

        if direction == "increasing":
            explanation = (
                "The measured value increased over the observed period. "
                "Review the dates and business factors behind this movement."
            )
        else:
            explanation = (
                "The measured value decreased or remained unchanged. "
                "Investigate possible contributing factors before deciding "
                "whether action is needed."
            )

    elif category == "outlier":
        explanation = (
            "Some values are unusually different from the rest of the data. "
            "Check the original records before correcting or removing them."
        )

    elif category == "correlation":
        explanation = (
            "These columns have a strong statistical relationship. "
            "This does not prove that one variable causes the other."
        )

    elif category == "data_quality":
        if "missing" in title.lower():
            explanation = (
                "Some entries are missing. Review the affected records "
                "and decide how those values should be handled."
            )
        else:
            explanation = (
                "Repeated rows were detected. Verify that they are true "
                "duplicates before removing them."
            )

    else:
        explanation = (
            "Review this finding against the original dataset."
        )

    return {
        "category": category,
        "severity": insight.get("severity", "info"),
        "title": title,
        "description": description,
        "explanation": explanation,
        "column": insight.get("column"),
        "details": details
    }


def _build_recommendations(insights):
    """Create practical recommendations."""

    recommendation_map = {
        "trend": (
            "Investigate the factors behind the observed trend. "
            "Compare dates, categories, and business activities."
        ),
        "outlier": (
            "Review unusual values against their original records "
            "before deciding whether to change them."
        ),
        "correlation": (
            "Explore relationships between related columns, but do not "
            "assume that correlation proves cause and effect."
        ),
        "data_quality": (
            "Review missing or duplicated records and clean a separate "
            "copy of the dataset."
        )
    }

    recommendations = []
    seen = set()

    for insight in insights:
        category = insight.get("category")
        recommendation = recommendation_map.get(category)

        if recommendation and recommendation not in seen:
            recommendations.append({
                "category": category,
                "recommendation": recommendation
            })
            seen.add(recommendation)

    if not recommendations:
        recommendations.append({
            "category": "general",
            "recommendation": (
                "Continue monitoring the dataset as more records become "
                "available."
            )
        })

    return recommendations


def _build_data_quality_summary(report):
    """Summarize the dataset's quality."""

    total_rows = report["total_rows"]
    total_columns = report["total_columns"]
    missing = report["total_missing_values"]
    duplicates = report["duplicate_rows"]

    total_cells = total_rows * total_columns

    missing_percentage = (
        round((missing / total_cells) * 100, 2)
        if total_cells else 0.0
    )

    if missing == 0 and duplicates == 0:
        assessment = (
            "No missing values or duplicate rows were detected."
        )
    else:
        parts = []

        if missing:
            parts.append(f"{missing} missing values were found")

        if duplicates:
            parts.append(f"{duplicates} duplicate rows were found")

        assessment = (
            ". ".join(parts)
            + ". Review these records before relying on the dataset."
        )

    return {
        "total_rows": total_rows,
        "total_columns": total_columns,
        "missing_values": missing,
        "missing_percentage": missing_percentage,
        "duplicate_rows": duplicates,
        "assessment": assessment
    }


def _explain_forecast(forecast_result):
    """Explain a forecast and its warnings."""

    if not forecast_result:
        return None

    model = forecast_result.get("model", "Forecast model")
    trend = forecast_result.get("trend", "undetermined")
    observations = forecast_result.get(
        "training_points",
        forecast_result.get(
            "training_observations",
            forecast_result.get("historical_observations")
        )
    )
    warnings = forecast_result.get("warnings", [])

    if trend == "increasing":
        explanation = (
            "The model projects an upward pattern based on historical data."
        )
    elif trend == "decreasing":
        explanation = (
            "The model projects a downward pattern based on historical data."
        )
    elif trend == "stable":
        explanation = (
            "The model projects a relatively stable pattern."
        )
    else:
        explanation = (
            "The forecast direction could not be clearly determined."
        )

    if observations is not None:
        explanation += (
            f" The model used {observations} historical observations."
        )

    explanation += (
        " Forecasts are estimates, not guaranteed future outcomes."
    )

    if warnings:
        explanation += (
            " Review the forecast warnings before interpreting predictions."
        )

    return {
        "model": model,
        "trend": trend,
        "explanation": explanation,
        "warnings": warnings
    }


def generate_ai_insights(
    records,
    forecast_result=None,
    trend_result=None
):
    """
    Generate explanations and recommendations from existing analytics.

    This is a local, rule-based engine. It does not use an external
    AI service or modify stored dataset records.
    """

    if not records:
        raise ValueError(
            "Cannot generate AI insights from an empty dataset."
        )

    automated_result = generate_insights(records)
    raw_insights = automated_result["insights"]

    findings = [
        _build_finding(insight)
        for insight in raw_insights
    ]

    recommendations = _build_recommendations(raw_insights)

    quality_report = inspect_data_quality(records)
    quality_summary = _build_data_quality_summary(quality_report)

    forecast_explanation = _explain_forecast(forecast_result)

    trend_explanation = None

    if trend_result:
        direction = trend_result.get("trend", "undetermined")
        percentage = trend_result.get(
            "overall_percentage_change",
            trend_result.get("percentage_change")
        )

        if percentage is not None:
            trend_text = (
                f"The overall change across the analyzed period was "
                f"{percentage:.2f}%."
            )
        else:
            trend_text = (
                "A percentage change could not be calculated."
            )

        trend_explanation = {
            "direction": direction,
            "explanation": (
                f"The analyzed trend is {direction}. {trend_text} "
                "This describes historical data, not a guaranteed future."
            )
        }

    executive_summary = (
        f"The analysis identified {len(findings)} finding(s). "
        f"{quality_summary['assessment']}"
    )

    return {
        "executive_summary": executive_summary,
        "summary": automated_result["summary"],
        "findings": findings,
        "recommendations": recommendations,
        "data_quality": quality_summary,
        "trend_explanation": trend_explanation,
        "forecast_explanation": forecast_explanation
    }
