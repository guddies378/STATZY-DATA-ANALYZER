
from io import BytesIO
from datetime import datetime

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)


def _safe_value(value):
    """Convert values into readable report text."""

    if value is None:
        return "N/A"

    if isinstance(value, (dict, list, tuple)):
        return str(value)

    try:
        if pd.isna(value):
            return "N/A"
    except (TypeError, ValueError):
        pass

    return str(value)


def generate_pdf_report(
    dataset_name,
    records,
    statistics=None,
    automated_insights=None,
    ai_insights=None,
    trend_result=None
):
    """Generate a downloadable PDF analysis report."""

    if not records:
        raise ValueError("Cannot generate a report from an empty dataset.")

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#2563EB"),
        fontSize=22,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#1D4ED8"),
        spaceBefore=14,
        spaceAfter=8
    ))

    story = []

    df = pd.DataFrame(records)

    story.append(Paragraph(
        "STATZY DATA ANALYZER",
        styles["ReportTitle"]
    ))

    story.append(Paragraph(
        "Dataset Analysis Report",
        styles["Heading2"]
    ))

    story.append(Spacer(1, 8))

    metadata = [
        ["Dataset", _safe_value(dataset_name)],
        ["Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
        ["Total Rows", str(len(df))],
        ["Total Columns", str(len(df.columns))]
    ]

    metadata_table = Table(metadata, colWidths=[45 * mm, 115 * mm])

    metadata_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#DBEAFE")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP")
    ]))

    story.append(metadata_table)

    # Executive summary

    if ai_insights:

        story.append(Paragraph(
            "Executive Summary",
            styles["SectionHeading"]
        ))

        story.append(Paragraph(
            _safe_value(ai_insights.get("executive_summary")),
            styles["BodyText"]
        ))

    
    # Descriptive statistics

    if statistics:

        story.append(Paragraph(
            "Dataset Statistics",
            styles["SectionHeading"]
        ))

        summary_data = [
            ["Metric", "Value"],
            ["Total Records", _safe_value(statistics.get("total_records"))],
            ["Total Columns", _safe_value(statistics.get("total_columns"))]
        ]

        summary_table = Table(
            summary_data,
            colWidths=[65 * mm, 95 * mm]
        )

        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DBEAFE")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 6)
        ]))

        story.append(summary_table)

        column_statistics = statistics.get("columns", {})

        for column, details in column_statistics.items():

            story.append(Paragraph(
                str(column),
                styles["Heading3"]
            ))

            table_data = [["Metric", "Value"]]

            for metric, value in details.items():

                table_data.append([
                    _safe_value(metric),
                    _safe_value(value)
                ])

            table = Table(
                table_data,
                colWidths=[65 * mm, 95 * mm],
                repeatRows=1
            )

            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DBEAFE")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP")
            ]))

            story.append(table)
            story.append(Spacer(1, 8))

        correlations = statistics.get("correlations", {})

        if correlations:

            story.append(Paragraph(
                "Correlation Analysis",
                styles["Heading3"]
            ))

            correlation_data = [["Column", "Related Column", "Correlation"]]

            for column, related_columns in correlations.items():

                for related_column, value in related_columns.items():

                    if column < related_column:

                        correlation_data.append([
                            str(column),
                            str(related_column),
                            _safe_value(value)
                        ])

            if len(correlation_data) > 1:

                table = Table(
                    correlation_data,
                    colWidths=[50 * mm, 65 * mm, 45 * mm],
                    repeatRows=1
                )

                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DBEAFE")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("PADDING", (0, 0), (-1, -1), 5)
                ]))

                story.append(table)


    # Automated findings

    findings = (
        ai_insights.get("findings", [])
        if ai_insights else []
    )

    if not findings and automated_insights:
        findings = automated_insights.get("insights", [])

    if findings:

        story.append(Paragraph(
            "Analysis Findings",
            styles["SectionHeading"]
        ))

        for finding in findings:

            story.append(Paragraph(
                _safe_value(finding.get("title", "Finding")),
                styles["Heading3"]
            ))

            story.append(Paragraph(
                _safe_value(finding.get("description", "")),
                styles["BodyText"]
            ))

            explanation = finding.get("explanation")

            if explanation:
                story.append(Paragraph(
                    f"<b>Explanation:</b> {_safe_value(explanation)}",
                    styles["BodyText"]
                ))

            story.append(Spacer(1, 6))

    # Recommendations

    recommendations = (
        ai_insights.get("recommendations", [])
        if ai_insights else []
    )

    if recommendations:

        story.append(Paragraph(
            "Recommendations",
            styles["SectionHeading"]
        ))

        for index, item in enumerate(recommendations, start=1):

            story.append(Paragraph(
                f"{index}. {_safe_value(item.get('recommendation'))}",
                styles["BodyText"]
            ))

            story.append(Spacer(1, 5))

    # Data quality

    quality = (
        ai_insights.get("data_quality")
        if ai_insights else None
    )

    if quality:

        story.append(Paragraph(
            "Data Quality Summary",
            styles["SectionHeading"]
        ))

        quality_data = [
            ["Metric", "Value"],
            ["Rows", _safe_value(quality.get("total_rows"))],
            ["Columns", _safe_value(quality.get("total_columns"))],
            ["Missing Values", _safe_value(quality.get("missing_values"))],
            ["Missing Percentage", f"{_safe_value(quality.get('missing_percentage'))}%"],
            ["Duplicate Rows", _safe_value(quality.get("duplicate_rows"))]
        ]

        table = Table(
            quality_data,
            colWidths=[75 * mm, 85 * mm]
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DBEAFE")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 6)
        ]))

        story.append(table)

        story.append(Paragraph(
            _safe_value(quality.get("assessment")),
            styles["BodyText"]
        ))

    # Trend summary

    if trend_result:

        story.append(Paragraph(
            "Advanced Trend Analysis",
            styles["SectionHeading"]
        ))

        for key in [
            "trend",
            "overall_percentage_change",
            "period_comparison"
        ]:

            if key in trend_result:

                story.append(Paragraph(
                    f"<b>{key.replace('_', ' ').title()}:</b> "
                    f"{_safe_value(trend_result[key])}",
                    styles["BodyText"]
                ))

    story.append(Spacer(1, 20))

    story.append(Paragraph(
        "Generated by STATZY DATA ANALYZER. "
        "Statistical findings and forecasts are estimates "
        "and should be interpreted with appropriate judgment.",
        styles["Italic"]
    ))

    document.build(story)

    buffer.seek(0)

    return buffer.getvalue()


def generate_excel_report(
    dataset_name,
    records,
    statistics=None,
    automated_insights=None,
    ai_insights=None,
    trend_result=None
):
    """Generate a downloadable multi-sheet Excel report."""

    if not records:
        raise ValueError("Cannot generate a report from an empty dataset.")

    buffer = BytesIO()

    df = pd.DataFrame(records)

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl"
    ) as writer:

        # Dataset records

        df.to_excel(
            writer,
            sheet_name="Dataset",
            index=False
        )

        # Dataset information

        metadata = pd.DataFrame([
            {"Metric": "Dataset Name", "Value": dataset_name},
            {"Metric": "Generated", "Value": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
            {"Metric": "Total Rows", "Value": len(df)},
            {"Metric": "Total Columns", "Value": len(df.columns)}
        ])

        metadata.to_excel(
            writer,
            sheet_name="Overview",
            index=False
        )


        # Statistics

        if statistics:

            summary_df = pd.DataFrame([
                {"Metric": "Total Records", "Value": statistics.get("total_records")},
                {"Metric": "Total Columns", "Value": statistics.get("total_columns")}
            ])

            summary_df.to_excel(
                writer,
                sheet_name="Statistics Summary",
                index=False
            )

            statistics_rows = []

            for column, details in statistics.get("columns", {}).items():

                for metric, value in details.items():

                    statistics_rows.append({
                        "Column": column,
                        "Metric": metric,
                        "Value": _safe_value(value)
                    })

            if statistics_rows:

                pd.DataFrame(statistics_rows).to_excel(
                    writer,
                    sheet_name="Column Statistics",
                    index=False
                )

            correlation_rows = []

            for column, related_columns in statistics.get("correlations", {}).items():

                for related_column, value in related_columns.items():

                    if column < related_column:

                        correlation_rows.append({
                            "Column A": column,
                            "Column B": related_column,
                            "Correlation": value
                        })

            if correlation_rows:

                pd.DataFrame(correlation_rows).to_excel(
                    writer,
                    sheet_name="Correlations",
                    index=False
                )


        # Findings

        findings = (
            ai_insights.get("findings", [])
            if ai_insights else []
        )

        if not findings and automated_insights:
            findings = automated_insights.get("insights", [])

        if findings:

            pd.DataFrame([
                {
                    "Category": item.get("category"),
                    "Severity": item.get("severity"),
                    "Title": item.get("title"),
                    "Description": item.get("description"),
                    "Explanation": item.get("explanation", "")
                }
                for item in findings
            ]).to_excel(
                writer,
                sheet_name="Findings",
                index=False
            )


        # Recommendations

        recommendations = (
            ai_insights.get("recommendations", [])
            if ai_insights else []
        )

        if recommendations:

            pd.DataFrame(recommendations).to_excel(
                writer,
                sheet_name="Recommendations",
                index=False
            )

        # Data quality

        quality = (
            ai_insights.get("data_quality")
            if ai_insights else None
        )

        if quality:

            pd.DataFrame([
                {"Metric": key, "Value": _safe_value(value)}
                for key, value in quality.items()
            ]).to_excel(
                writer,
                sheet_name="Data Quality",
                index=False
            )

        # Trend analysis

        if trend_result:

            trend_rows = []

            for key, value in trend_result.items():

                if key == "historical_data" and isinstance(value, list):
                    pd.DataFrame(value).to_excel(
                        writer,
                        sheet_name="Trend History",
                        index=False
                    )

                else:
                    trend_rows.append({
                        "Metric": key,
                        "Value": _safe_value(value)
                    })

            if trend_rows:

                pd.DataFrame(trend_rows).to_excel(
                    writer,
                    sheet_name="Trend Summary",
                    index=False
                )

        # Basic worksheet formatting

        for worksheet in writer.book.worksheets:

            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

            for column_cells in worksheet.columns:

                max_length = max(
                    len(str(cell.value or ""))
                    for cell in column_cells
                )

                column_letter = column_cells[0].column_letter

                worksheet.column_dimensions[column_letter].width = min(
                    max(max_length + 2, 12),
                    45
                )

    buffer.seek(0)

    return buffer.getvalue()
