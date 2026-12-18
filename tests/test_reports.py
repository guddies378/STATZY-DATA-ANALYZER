import base64
from io import BytesIO
import re
import zlib

import pytest
from openpyxl import load_workbook

from app.reports.generator import (
    generate_excel_report,
    generate_pdf_report,
)


def _decoded_pdf_content(pdf):
    content_streams = []
    for match in re.finditer(rb"stream\r?\n", pdf):
        end = pdf.find(b"endstream", match.end())
        if end < 0:
            continue
        stream = pdf[match.end():end].rstrip(b"\r\n")
        try:
            content_streams.append(
                zlib.decompress(base64.a85decode(stream, adobe=True))
            )
        except (ValueError, zlib.error):
            continue
    return b"\n".join(content_streams)


def test_pdf_report_renders_user_text_and_analysis_sections():
    pdf = generate_pdf_report(
        dataset_name="Sales <Q4> & returns",
        records=[
            {"product": "Widget <b>One</b>", "sales": 12},
            {"product": "Widget Two", "sales": 18},
        ],
        statistics={
            "total_records": 2,
            "total_columns": 2,
            "columns": {
                "product <name>": {"unique_values": 2},
                "sales": {"mean": 15},
            },
            "correlations": {},
        },
        automated_insights={
            "summary": {
                "total_insights": 1,
                "outlier_insights": 1,
            }
        },
        ai_insights={
            "executive_summary": "Sales increased <strong>this quarter</strong>.",
            "summary": {
                "total_insights": 1,
                "outlier_insights": 1,
            },
            "findings": [
                {
                    "title": "Review <tag>",
                    "category": "outlier",
                    "description": "Check the & value.",
                    "details": {"outlier_count": 2, "examples": [90, 120]},
                }
            ],
            "forecast_explanation": {
                "explanation": "Projected sales trend.",
                "warnings": ["Forecast is an estimate."],
            },
        },
        trend_result={
            "date_column": "date",
            "target_column": "sales",
            "aggregation": "sum",
            "observations": 2,
            "trend": "upward",
            "overall_percentage_change": 50,
            "period_comparison": {"available": False},
            "historical_data": [
                {"date": "2026-01-01", "actual": 10, "moving_average": 10},
                {"date": "2026-01-02", "actual": 15, "moving_average": 12.5},
            ],
        },
        forecast_result={
            "model": "Linear Regression",
            "date_column": "date",
            "target_column": "sales",
            "aggregation": "sum",
            "trend": "increasing",
            "training_points": 2,
            "forecast_periods": 2,
            "frequency_method": "inferred",
            "warnings": ["Limited historical data."],
            "forecast": [
                {"date": "2026-01-03", "predicted": 20},
                {"date": "2026-01-04", "predicted": 25},
            ],
        },
    )

    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 1_000
    content = _decoded_pdf_content(pdf)
    assert b"Executive Summary" in content
    assert b"Analysis Snapshot" in content
    assert b"Review" in content and b"tag" in content
    assert b"Outlier Count" in content
    assert b"Historical trend preview" in content
    assert b"Forecast warning" in content
    assert b"Forecast detail" in content
    assert b"2026-01-03" in content


def test_excel_report_is_formatted_and_formula_safe():
    excel = generate_excel_report(
        dataset_name="Sales report",
        records=[
            {
                "product": '=HYPERLINK("https://example.invalid")',
                "=formula header": "=1+1",
                "sales": 12,
            },
            {"product": "Widget", "=formula header": "plain text", "sales": 18},
        ],
        statistics={
            "total_records": 2,
            "total_columns": 2,
            "columns": {"sales": {"mean": 15}},
            "correlations": {},
        },
        ai_insights={
            "executive_summary": "The dataset has one outlier finding.",
            "summary": {
                "total_insights": 1,
                "outlier_insights": 1,
                "data_quality_insights": 0,
            },
            "findings": [
                {
                    "category": "quality",
                    "severity": "info",
                    "title": "Check data",
                    "column": "sales",
                    "description": "Review records.",
                    "explanation": "",
                    "details": {"review_count": 2},
                }
            ],
            "recommendations": [{"recommendation": "Review source values."}],
            "data_quality": {
                "missing_values": 1,
                "missing_percentage": 10,
                "duplicate_rows": 0,
                "assessment": "Review one missing value.",
            },
            "trend_explanation": {
                "direction": "upward",
                "explanation": "Historical sales increased.",
            },
            "forecast_explanation": {
                "model": "Linear Regression",
                "explanation": "Forecast is an estimate.",
                "warnings": [],
            },
        },
        trend_result={
            "trend": "upward",
            "overall_percentage_change": 50,
            "period_comparison": {"available": False},
            "historical_data": [
                {"date": "2026-01-01", "actual": 10},
                {"date": "2026-01-02", "actual": 15},
            ],
        },
        forecast_result={
            "model": "Linear Regression",
            "target_column": "sales",
            "warnings": ["Limited historical data."],
            "historical_data": [
                {"date": "2026-01-01", "actual": 10},
            ],
            "forecast": [
                {"date": "2026-01-03", "predicted": 20},
                {"date": "2026-01-04", "predicted": 25},
            ],
        },
    )

    workbook = load_workbook(BytesIO(excel), data_only=False)

    assert workbook.sheetnames[:3] == [
        "Dataset",
        "Overview",
        "Statistics Summary",
    ]

    dataset_sheet = workbook["Dataset"]
    dangerous_value = dataset_sheet["A2"]
    assert dangerous_value.value.startswith("'=")
    assert dangerous_value.data_type != "f"
    assert dataset_sheet["B1"].value.startswith("'=")
    assert dataset_sheet["B1"].data_type != "f"
    assert dataset_sheet["B2"].value.startswith("'=")
    assert dataset_sheet["B2"].data_type != "f"
    assert dataset_sheet.freeze_panes == "A2"
    assert dataset_sheet.auto_filter.ref == "A1:C3"
    assert dataset_sheet["A1"].fill.fgColor.rgb.endswith("111613")
    assert "Findings" in workbook.sheetnames
    assert "Recommendations" in workbook.sheetnames
    assert "Insight Summary" in workbook.sheetnames
    assert "Data Quality" in workbook.sheetnames
    assert "Analysis Notes" in workbook.sheetnames
    assert "Trend Summary" in workbook.sheetnames
    assert "Trend History" in workbook.sheetnames
    assert "Forecast Summary" in workbook.sheetnames
    assert "Forecast Values" in workbook.sheetnames
    assert "Forecast History" in workbook.sheetnames

    overview = {
        row[0].value: row[1].value
        for row in workbook["Overview"].iter_rows(min_row=2)
    }
    assert overview["Executive Summary"] == (
        "The dataset has one outlier finding."
    )
    assert overview["Total Findings"] == 1
    assert overview["Recommendations"] == 1

    findings_sheet = workbook["Findings"]
    headers = [cell.value for cell in findings_sheet[1]]
    evidence_column = headers.index("Evidence") + 1
    assert '"review_count": 2' in findings_sheet.cell(
        row=2,
        column=evidence_column
    ).value
    assert "sales" == findings_sheet.cell(
        row=2,
        column=headers.index("Affected Column") + 1
    ).value
    insight_counts = {
        row[0].value: row[1].value
        for row in workbook["Insight Summary"].iter_rows(min_row=2)
    }
    assert insight_counts["Total Insights"] == 1
    assert insight_counts["Outlier"] == 1
    assert workbook["Trend History"].max_row == 3


@pytest.mark.parametrize(
    "generator",
    [generate_pdf_report, generate_excel_report],
)
def test_reports_reject_empty_records(generator):
    with pytest.raises(ValueError, match="empty dataset"):
        generator(dataset_name="Empty", records=[])
