
from io import BytesIO
from datetime import datetime
from html import escape
import json

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from openpyxl.styles import Alignment, Font, PatternFill


_ACCENT = colors.HexColor("#B7EF55")
_INK = colors.HexColor("#111613")
_TEXT = colors.HexColor("#26332B")
_MUTED = colors.HexColor("#657269")
_BORDER = colors.HexColor("#DCE4DD")
_PALE = colors.HexColor("#F3F7F1")
_WHITE = colors.white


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


def _report_text(value):
    raw_text = _safe_value(value)
    raw_text = "".join(
        character
        for character in raw_text
        if character in "\t\n\r" or ord(character) >= 32
    )
    return escape(raw_text, quote=False).replace("\n", "<br/>")


def _paragraph(value, style):
    return Paragraph(_report_text(value), style)


def _report_table(rows, widths, header=True):
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        name="ReportTableBody",
        parent=styles["BodyText"],
        textColor=_TEXT,
        fontSize=8.5,
        leading=11
    )
    header_style = ParagraphStyle(
        name="ReportTableHeader",
        parent=body_style,
        textColor=_WHITE,
        fontName="Helvetica-Bold"
    )
    data = [
        [
            _paragraph(
                value,
                header_style if header and row_index == 0 else body_style
            )
            for value in row
        ]
        for row_index, row in enumerate(rows)
    ]

    table = Table(
        data,
        colWidths=widths,
        repeatRows=1 if header else 0,
        hAlign="LEFT"
    )
    style = [
        ("GRID", (0, 0), (-1, -1), 0.45, _BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [_WHITE, _PALE]),
    ]
    if header:
        style.extend([
            ("BACKGROUND", (0, 0), (-1, 0), _INK),
            ("TEXTCOLOR", (0, 0), (-1, 0), _WHITE),
        ])
    table.setStyle(TableStyle(style))
    return table


def _draw_page_chrome(canvas, document):
    canvas.saveState()
    page_width, page_height = A4
    left = document.leftMargin
    right = page_width - document.rightMargin

    canvas.setFillColor(_INK)
    canvas.rect(0, page_height - 11 * mm, page_width, 11 * mm, fill=1, stroke=0)
    canvas.setFillColor(_ACCENT)
    canvas.rect(left, page_height - 11 * mm, 8 * mm, 1.1 * mm, fill=1, stroke=0)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(_WHITE)
    canvas.drawString(left + 11 * mm, page_height - 7.3 * mm, "STATZY  /  DATA INTELLIGENCE")

    canvas.setStrokeColor(_BORDER)
    canvas.line(left, 13 * mm, right, 13 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(_MUTED)
    canvas.drawString(left, 8.5 * mm, "STATZY DATA ANALYZER  ·  Generated analysis")
    canvas.drawRightString(right, 8.5 * mm, f"Page {document.page}")
    canvas.restoreState()


def _safe_excel_value(value):
    if isinstance(value, (dict, list, tuple)):
        value = str(value)
    if isinstance(value, str):
        value = "".join(
            character
            for character in value
            if character in "\t\n\r" or ord(character) >= 32
        )
        if value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value


def _structured_value(value):
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return _safe_value(value)


def _insight_summary_rows(summary):
    if not summary:
        return []

    rows = [["Insight category", "Findings"]]
    for key, value in summary.items():
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            label = (
                "Total Insights"
                if key == "total_insights"
                else key.replace("_insights", "").replace("_", " ").title()
            )
            rows.append([label, value])
    return rows if len(rows) > 1 else []


def generate_pdf_report(
    dataset_name,
    records,
    statistics=None,
    automated_insights=None,
    ai_insights=None,
    trend_result=None,
    forecast_result=None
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
        topMargin=20 * mm,
        bottomMargin=19 * mm,
        title=f"{_safe_value(dataset_name)} · STATZY Analysis Report",
        author="STATZY DATA ANALYZER",
        subject="Dataset analysis and insights"
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        alignment=TA_LEFT,
        textColor=_INK,
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=30,
        spaceAfter=3
    ))

    styles.add(ParagraphStyle(
        name="ReportSubtitle",
        parent=styles["Normal"],
        textColor=_MUTED,
        fontSize=11,
        leading=16,
        spaceAfter=14
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        textColor=_INK,
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        keepWithNext=True,
        spaceBefore=14,
        spaceAfter=7
    ))

    styles.add(ParagraphStyle(
        name="ReportSubheading",
        parent=styles["Heading3"],
        textColor=_TEXT,
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        keepWithNext=True,
        spaceBefore=9,
        spaceAfter=5
    ))

    styles.add(ParagraphStyle(
        name="ReportBody",
        parent=styles["BodyText"],
        textColor=_TEXT,
        fontSize=9,
        leading=13,
        spaceAfter=5
    ))

    styles.add(ParagraphStyle(
        name="ReportFootnote",
        parent=styles["Italic"],
        textColor=_MUTED,
        fontSize=8,
        leading=11,
        spaceBefore=8
    ))

    story = []

    df = pd.DataFrame(records)

    story.append(Paragraph(
        "STATZY DATA ANALYZER",
        styles["ReportTitle"]
    ))

    story.append(Paragraph(
        "Dataset analysis report",
        styles["ReportSubtitle"]
    ))

    metadata = [
        ["Dataset", _safe_value(dataset_name)],
        ["Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
        ["Total Rows", str(len(df))],
        ["Total Columns", str(len(df.columns))]
    ]

    story.append(_report_table(
        [["Report detail", "Value"]] + metadata,
        [48 * mm, 126 * mm]
    ))

    analysis_summary = (
        (ai_insights or {}).get("summary")
        or (automated_insights or {}).get("summary")
    )
    insight_summary = _insight_summary_rows(analysis_summary)
    if insight_summary:
        story.append(Paragraph("Analysis Snapshot", styles["SectionHeading"]))
        story.append(_report_table(insight_summary, [112 * mm, 62 * mm]))

    if ai_insights and ai_insights.get("executive_summary"):
        story.append(Paragraph("Executive Summary", styles["SectionHeading"]))
        story.append(_paragraph(
            ai_insights["executive_summary"],
            styles["ReportBody"]
        ))

    preview_columns = list(df.columns[:6])
    preview_rows = [
        [
            (
                _safe_value(value)[:117] + "..."
                if len(_safe_value(value)) > 120
                else _safe_value(value)
            )
            for value in row
        ]
        for row in df[preview_columns].head(12).values.tolist()
    ]
    if preview_columns:
        story.append(Paragraph("Dataset preview", styles["SectionHeading"]))
        preview_width = 174 * mm / len(preview_columns)
        story.append(_report_table(
            [preview_columns] + preview_rows,
            [preview_width] * len(preview_columns)
        ))
        if len(df) > 12 or len(df.columns) > 6:
            story.append(_paragraph(
                "Preview limited to the first 12 records and 6 columns. "
                "The Excel report contains the complete dataset.",
                styles["ReportFootnote"]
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

        story.append(_report_table(summary_data, [65 * mm, 109 * mm]))

        column_statistics = statistics.get("columns", {})

        for column, details in column_statistics.items():

            story.append(_paragraph(
                column,
                styles["ReportSubheading"]
            ))

            table_data = [["Metric", "Value"]]

            for metric, value in details.items():

                table_data.append([
                    _safe_value(metric),
                    _safe_value(value)
                ])

            story.append(_report_table(table_data, [65 * mm, 109 * mm]))
            story.append(Spacer(1, 8))

        correlations = statistics.get("correlations", {})

        if correlations:

            story.append(Paragraph(
                "Correlation Analysis",
                styles["ReportSubheading"]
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

                story.append(_report_table(
                    correlation_data,
                    [52 * mm, 72 * mm, 50 * mm]
                ))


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

            story.append(_paragraph(
                finding.get("title", "Finding"),
                styles["ReportSubheading"]
            ))

            finding_context = [
                ["Finding detail", "Value"],
                ["Category", finding.get("category", "general")],
                ["Severity", finding.get("severity", "info")],
                ["Affected column", finding.get("column") or "Not specified"],
            ]
            for key, value in (finding.get("details") or {}).items():
                finding_context.append([
                    key.replace("_", " ").title(),
                    _structured_value(value),
                ])
            story.append(_report_table(
                finding_context,
                [48 * mm, 126 * mm]
            ))

            story.append(_paragraph(
                finding.get("description", ""),
                styles["ReportBody"]
            ))

            explanation = finding.get("explanation")

            if explanation:
                story.append(Paragraph(
                    f"<b>Explanation:</b> "
                    f"{_report_text(explanation)}",
                    styles["ReportBody"]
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
            category = item.get("category")
            recommendation_text = _safe_value(
                item.get("recommendation")
            )
            if category:
                recommendation_text = f"[{category}] {recommendation_text}"

            story.append(_paragraph(
                f"{index}. {recommendation_text}",
                styles["ReportBody"]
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

        story.append(_report_table(quality_data, [75 * mm, 99 * mm]))
        story.append(_paragraph(
            quality.get("assessment"),
            styles["ReportBody"]
        ))

    # Trend and forecast explanations

    trend_explanation = (ai_insights or {}).get("trend_explanation")
    forecast_explanation = (ai_insights or {}).get("forecast_explanation")
    if trend_result or trend_explanation:
        story.append(Paragraph(
            "Trend Analysis",
            styles["SectionHeading"]
        ))

        if trend_result:
            trend_rows = [["Metric", "Value"]]
            for key in (
                "date_column",
                "target_column",
                "aggregation",
                "observations",
                "trend",
                "overall_percentage_change",
            ):
                if key in trend_result:
                    trend_rows.append([
                        key.replace("_", " ").title(),
                        _structured_value(trend_result[key]),
                    ])

            for key, value in (trend_result.get("period_comparison") or {}).items():
                trend_rows.append([
                    f"Period comparison - {key.replace('_', ' ').title()}",
                    _structured_value(value),
                ])
            if len(trend_rows) > 1:
                story.append(_report_table(
                    trend_rows,
                    [62 * mm, 112 * mm]
                ))

            history = trend_result.get("historical_data") or []
            history_columns = list(history[0].keys()) if history else []
            if history_columns:
                story.append(Paragraph(
                    "Historical trend preview",
                    styles["ReportSubheading"]
                ))
                story.append(_report_table(
                    [history_columns] + [
                        [_structured_value(row.get(column)) for column in history_columns]
                        for row in history[:12]
                    ],
                    [174 * mm / len(history_columns)] * len(history_columns)
                ))
                if len(history) > 12:
                    story.append(_paragraph(
                        "Showing the first 12 historical observations. "
                        "The Excel report contains the complete trend history.",
                        styles["ReportFootnote"]
                    ))

        if trend_explanation:
            story.append(_paragraph(
                trend_explanation.get("explanation", ""),
                styles["ReportBody"]
            ))

    if forecast_explanation or forecast_result:
        story.append(Paragraph("Forecast", styles["SectionHeading"]))
        if forecast_result:
            forecast_rows = [["Forecast detail", "Value"]]
            for key in (
                "model",
                "date_column",
                "target_column",
                "aggregation",
                "trend",
                "training_points",
                "forecast_periods",
                "frequency_method",
            ):
                if key in forecast_result:
                    forecast_rows.append([
                        key.replace("_", " ").title(),
                        _structured_value(forecast_result[key]),
                    ])
            if len(forecast_rows) > 1:
                story.append(_report_table(
                    forecast_rows,
                    [62 * mm, 112 * mm]
                ))

            predictions = forecast_result.get("forecast") or []
            if predictions:
                prediction_columns = list(predictions[0].keys())
                story.append(_report_table(
                    [prediction_columns] + [
                        [_structured_value(row.get(column)) for column in prediction_columns]
                        for row in predictions
                    ],
                    [174 * mm / len(prediction_columns)] * len(prediction_columns)
                ))

        if forecast_explanation:
            story.append(_paragraph(
                forecast_explanation.get("explanation", ""),
                styles["ReportBody"]
            ))
        warnings = (
            (forecast_result or {}).get("warnings")
            or (forecast_explanation or {}).get("warnings")
            or []
        )
        if warnings:
            story.append(_report_table(
                [["Forecast warning"]] + [[warning] for warning in warnings],
                [174 * mm]
            ))

    story.append(Spacer(1, 20))

    story.append(Paragraph(
        "Generated by STATZY DATA ANALYZER. "
        "Statistical findings and forecasts are estimates "
        "and should be interpreted with appropriate judgment.",
        styles["ReportFootnote"]
    ))

    document.build(
        story,
        onFirstPage=_draw_page_chrome,
        onLaterPages=_draw_page_chrome
    )

    buffer.seek(0)

    return buffer.getvalue()


def generate_excel_report(
    dataset_name,
    records,
    statistics=None,
    automated_insights=None,
    ai_insights=None,
    trend_result=None,
    forecast_result=None
):
    """Generate a downloadable multi-sheet Excel report."""

    if not records:
        raise ValueError("Cannot generate a report from an empty dataset.")

    buffer = BytesIO()

    df = pd.DataFrame(records).apply(
        lambda column: column.map(_safe_excel_value)
    )
    df.columns = [_safe_excel_value(column) for column in df.columns]

    report_findings = (
        (ai_insights or {}).get("findings")
        or (automated_insights or {}).get("insights", [])
    )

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

        overview_rows = [
            {"Metric": "Dataset Name", "Value": _safe_excel_value(dataset_name)},
            {"Metric": "Generated", "Value": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
            {"Metric": "Total Rows", "Value": len(df)},
            {"Metric": "Total Columns", "Value": len(df.columns)}
        ]
        if ai_insights and ai_insights.get("executive_summary"):
            overview_rows.append({
                "Metric": "Executive Summary",
                "Value": ai_insights["executive_summary"],
            })
        if ai_insights:
            overview_rows.extend([
                {
                    "Metric": "Total Findings",
                    "Value": len(report_findings),
                },
                {
                    "Metric": "Recommendations",
                    "Value": len(ai_insights.get("recommendations", [])),
                },
            ])
            quality_summary = ai_insights.get("data_quality") or {}
            for key in (
                "missing_values",
                "missing_percentage",
                "duplicate_rows",
                "assessment",
            ):
                if key in quality_summary:
                    overview_rows.append({
                        "Metric": f"Data Quality - {key.replace('_', ' ').title()}",
                        "Value": _safe_excel_value(quality_summary[key]),
                    })

        metadata = pd.DataFrame(overview_rows)

        metadata.to_excel(
            writer,
            sheet_name="Overview",
            index=False
        )


        # Statistics

        if statistics:

            summary_rows = [
                {"Metric": "Total Records", "Value": statistics.get("total_records")},
                {"Metric": "Total Columns", "Value": statistics.get("total_columns")}
            ]
            quality_summary = (ai_insights or {}).get("data_quality") or {}
            for key, label in (
                ("missing_values", "Missing Values"),
                ("missing_percentage", "Missing Percentage"),
                ("duplicate_rows", "Duplicate Rows"),
            ):
                if key in quality_summary:
                    summary_rows.append({
                        "Metric": label,
                        "Value": quality_summary[key],
                    })
            summary_df = pd.DataFrame(summary_rows)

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

        analysis_summary = (
            (ai_insights or {}).get("summary")
            or (automated_insights or {}).get("summary")
        )
        insight_summary = _insight_summary_rows(analysis_summary)
        if insight_summary:
            pd.DataFrame(
                insight_summary[1:],
                columns=insight_summary[0]
            ).to_excel(
                writer,
                sheet_name="Insight Summary",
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
                    "Affected Column": item.get("column"),
                    "Description": item.get("description"),
                    "Explanation": item.get("explanation", ""),
                    "Evidence": _structured_value(item.get("details") or {}),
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

        analysis_notes = []
        if ai_insights:
            for key, title in (
                ("trend_explanation", "Trend Explanation"),
                ("forecast_explanation", "Forecast Explanation"),
            ):
                explanation = ai_insights.get(key)
                if explanation:
                    analysis_notes.append({
                        "Analysis": title,
                        "Details": _structured_value(explanation),
                    })
        if analysis_notes:
            pd.DataFrame(analysis_notes).to_excel(
                writer,
                sheet_name="Analysis Notes",
                index=False
            )

        if forecast_result:
            forecast_summary = [
                {"Metric": key.replace("_", " ").title(), "Value": _structured_value(value)}
                for key, value in forecast_result.items()
                if key not in {"forecast", "historical_data", "warnings"}
            ]
            warnings = forecast_result.get("warnings") or []
            forecast_summary.extend(
                {"Metric": "Warning", "Value": warning}
                for warning in warnings
            )
            if forecast_summary:
                pd.DataFrame(forecast_summary).to_excel(
                    writer,
                    sheet_name="Forecast Summary",
                    index=False
                )

            forecast_values = forecast_result.get("forecast") or []
            if forecast_values:
                pd.DataFrame(forecast_values).to_excel(
                    writer,
                    sheet_name="Forecast Values",
                    index=False
                )

            forecast_history = forecast_result.get("historical_data") or []
            if forecast_history:
                pd.DataFrame(forecast_history).to_excel(
                    writer,
                    sheet_name="Forecast History",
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
                        "Value": _structured_value(value)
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
            worksheet.sheet_view.showGridLines = False
            worksheet.sheet_properties.tabColor = "B7EF55"
            if worksheet.max_row and worksheet.max_column:
                worksheet.auto_filter.ref = worksheet.dimensions

            worksheet.row_dimensions[1].height = 23

            for row_index, row in enumerate(
                worksheet.iter_rows(),
                start=1
            ):
                for cell in row:
                    if cell.data_type == "f":
                        cell.value = "'" + str(cell.value)
                    if row_index == 1:
                        cell.fill = PatternFill("solid", fgColor="111613")
                        cell.font = Font(
                            name="Aptos",
                            size=10,
                            bold=True,
                            color="B7EF55"
                        )
                    else:
                        cell.fill = PatternFill(
                            "solid",
                            fgColor="F3F7F1" if row_index % 2 == 0 else "FFFFFF"
                        )
                        cell.font = Font(
                            name="Aptos",
                            size=10,
                            color="26332B"
                        )
                    cell.alignment = Alignment(
                        vertical="top",
                        wrap_text=True
                    )

            for column_cells in worksheet.columns:
                max_length = max(
                    (len(str(cell.value or "")) for cell in column_cells),
                    default=10
                )
                column_letter = column_cells[0].column_letter

                worksheet.column_dimensions[column_letter].width = min(
                    max(max_length + 2, 12),
                    48
                )

        if "Overview" in writer.book.sheetnames:
            writer.book.active = writer.book.sheetnames.index("Overview")
        writer.book.properties.title = f"{_safe_value(dataset_name)} · STATZY Report"
        writer.book.properties.creator = "STATZY DATA ANALYZER"

    buffer.seek(0)

    return buffer.getvalue()
