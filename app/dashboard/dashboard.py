
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import SessionLocal
from app.models import Dataset, DataRecord
from app.analytics.statistics import (
    analyze_dataset,
    detect_datetime_column
)
from app.analytics.insights import generate_insights
from app.analytics.predictive import forecast_dataset
from app.analytics.trends import analyze_trends
from app.analytics.cleaning import (
    inspect_data_quality,
    clean_dataset
)
from app.ai.insights import generate_ai_insights
from app.upload import upload_dataset
from app.reports.generator import (
    generate_pdf_report,
    generate_excel_report
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="STATZY DATA ANALYZER",
    page_icon="📊",
    layout="wide"
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown("""
<style>
    .main {
        background-color: #111827;
    }

    .statzy-title {
        font-size: 32px;
        font-weight: 800;
        color: #3b82f6;
    }

    .statzy-subtitle {
        color: #94a3b8;
        font-size: 15px;
    }

    div[data-testid="stMetric"] {
        background-color: #1e293b;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #334155;
    }

    div[data-testid="stMetricLabel"] {
        color: #cbd5e1;
    }

    div[data-testid="stMetricValue"] {
        color: #ffffff;
        font-weight: 700;
    }

    div[data-testid="stDataFrame"] {
        border-radius: 10px;
    }

    .insight-card {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 14px;
    }

    .insight-title {
        color: #f8fafc;
        font-size: 17px;
        font-weight: 700;
        margin-bottom: 8px;
    }

    .insight-description {
        color: #cbd5e1;
        font-size: 14px;
        line-height: 1.6;
    }

    .insight-category {
        color: #60a5fa;
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        margin-bottom: 8px;
    }

    .insight-warning {
        color: #fbbf24;
        font-weight: 700;
    }

    .insight-info {
        color: #60a5fa;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DATABASE FUNCTIONS
# --------------------------------------------------

def get_datasets():
    db = SessionLocal()

    try:
        return db.query(Dataset).order_by(
            Dataset.id.desc()
        ).all()

    finally:
        db.close()


def get_dataset_records(dataset_id):
    db = SessionLocal()

    try:
        records = db.query(DataRecord).filter(
            DataRecord.dataset_id == dataset_id
        ).all()

        return [
            record.record_data
            for record in records
        ]

    finally:
        db.close()


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    '<div class="statzy-title">📊 STATZY DATA ANALYZER</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="statzy-subtitle">'
    'Your intelligent data analytics workspace'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("STATZY")

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Dataset Explorer",
        "Statistics",
        "Visualizations",
        "Automated Insights",
        "Predictive Analytics",
        "Advanced Trend Analysis",
        "Data Quality & Cleaning",
        "AI-Powered Data Insights",
        "Report Generation"
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "STATZY DATA ANALYZER v1.0.0"
)


# --------------------------------------------------
# LOAD DATASETS
# --------------------------------------------------

datasets = get_datasets()


# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------

if page == "Overview":

    st.header("Dashboard Overview")

    total_datasets = len(datasets)

    total_records = 0
    total_columns = 0

    for dataset in datasets:

        records = get_dataset_records(dataset.id)

        total_records += len(records)

        if records:
            total_columns += len(records[0])

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Datasets",
        total_datasets
    )

    col2.metric(
        "Total Records",
        total_records
    )

    col3.metric(
        "Total Columns",
        total_columns
    )

    st.subheader("Recent Datasets")

    if datasets:

        dataset_table = pd.DataFrame([
            {
                "ID": dataset.id,
                "Dataset Name": dataset.name,
                "Filename": dataset.filename,
                "Created": str(dataset.created_at)
            }
            for dataset in datasets
        ])

        st.dataframe(
            dataset_table,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "No datasets have been uploaded yet."
        )


# --------------------------------------------------
# DATASET EXPLORER
# --------------------------------------------------

elif page == "Dataset Explorer":

    st.header("Dataset Explorer")

    st.subheader("Upload New Dataset")

    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=["csv", "xlsx", "xls"],
        help="Supported formats: CSV, XLSX and XLS."
    )

    if uploaded_file is not None:

        st.write(
            "Selected file:",
            uploaded_file.name
        )

        st.caption(
            f"File size: {uploaded_file.size / 1024:.2f} KB"
        )

        if st.button(
            "Upload Dataset",
            type="primary",
            use_container_width=True
        ):

            db = SessionLocal()

            try:

                with st.spinner(
                    "Uploading and processing your dataset..."
                ):

                    result = upload_dataset(
                        db,
                        uploaded_file.getvalue(),
                        uploaded_file.name
                    )

                st.success(
                    "Dataset uploaded successfully!"
                )

                st.write(
                    f"**Dataset Name:** {result['dataset_name']}"
                )

                st.write(
                    f"**Dataset ID:** {result['dataset_id']}"
                )

                st.write(
                    f"**Total Records:** {result['total_records']}"
                )

                st.write(
                    f"**Total Columns:** {len(result['columns'])}"
                )

                st.write(
                    "**Columns:**",
                    ", ".join(result["columns"])
                )

                st.rerun()

            except Exception as error:

                db.rollback()

                st.error(
                    f"Upload failed: {error}"
                )

            finally:
                db.close()

    st.divider()

    st.subheader("Your Existing Datasets")

    datasets = get_datasets()

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda item: (
                f"{item.name} (ID: {item.id})"
            )
        )

        records = get_dataset_records(
            selected_dataset.id
        )

        if records:

            df = pd.DataFrame(records)

            st.subheader(
                selected_dataset.name
            )

            col1, col2 = st.columns(2)

            col1.metric(
                "Total Records",
                len(df)
            )

            col2.metric(
                "Total Columns",
                len(df.columns)
            )

            st.subheader("Dataset Preview")

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.warning(
                "This dataset contains no records."
            )

    else:

        st.info(
            "No datasets available. Upload your first dataset above."
        )


# --------------------------------------------------
# STATISTICS
# --------------------------------------------------

elif page == "Statistics":

    st.header("Statistical Analysis")

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda item: (
                f"{item.name} (ID: {item.id})"
            ),
            key="statistics_dataset"
        )

        records = get_dataset_records(
            selected_dataset.id
        )

        if records:

            statistics = analyze_dataset(records)

            st.subheader("Dataset Summary")

            col1, col2 = st.columns(2)

            col1.metric(
                "Total Records",
                statistics["total_records"]
            )

            col2.metric(
                "Total Columns",
                statistics["total_columns"]
            )

            st.subheader("Column Statistics")

            for column, result in statistics["columns"].items():

                with st.expander(
                    f"{column} — {result['data_type'].title()}"
                ):

                    st.json(result)

            st.subheader("Correlation Analysis")

            if statistics["correlations"]:

                correlation_df = pd.DataFrame(
                    statistics["correlations"]
                )

                fig = px.imshow(
                    correlation_df,
                    text_auto=".2f",
                    color_continuous_scale="RdBu_r",
                    zmin=-1,
                    zmax=1,
                    title="Correlation Matrix"
                )

                fig.update_layout(
                    template="plotly_white"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            else:

                st.info(
                    "At least two numeric columns are required "
                    "for correlation analysis."
                )

        else:

            st.warning(
                "This dataset contains no records."
            )

    else:

        st.info(
            "No datasets available."
        )


# --------------------------------------------------
# VISUALIZATIONS
# --------------------------------------------------

elif page == "Visualizations":

    st.header("Interactive Data Visualizations")

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda item: (
                f"{item.name} (ID: {item.id})"
            ),
            key="visualization_dataset"
        )

        records = get_dataset_records(
            selected_dataset.id
        )

        if records:

            df = pd.DataFrame(records)

            numeric_columns = df.select_dtypes(
                include="number"
            ).columns.tolist()

            categorical_columns = [
                column
                for column in df.columns
                if column not in numeric_columns
                and not pd.api.types.is_datetime64_any_dtype(
                    df[column]
                )
            ]

            chart_type = st.selectbox(
                "Choose Chart Type",
                [
                    "Bar Chart",
                    "Histogram",
                    "Line Chart",
                    "Correlation Heatmap"
                ]
            )

            fig = None

            # BAR CHART

            if chart_type == "Bar Chart":

                if categorical_columns:

                    category = st.selectbox(
                        "Category Column",
                        categorical_columns
                    )

                    value = st.selectbox(
                        "Value Column",
                        ["Record Count"] + numeric_columns
                    )

                    if value == "Record Count":

                        chart_data = (
                            df[category]
                            .fillna("Missing")
                            .value_counts()
                            .reset_index()
                        )

                        chart_data.columns = [
                            category,
                            "count"
                        ]

                        fig = px.bar(
                            chart_data,
                            x=category,
                            y="count",
                            title=f"Count by {category}"
                        )

                    else:

                        chart_data = (
                            df.groupby(
                                category,
                                dropna=False
                            )[value]
                            .sum()
                            .reset_index()
                        )

                        fig = px.bar(
                            chart_data,
                            x=category,
                            y=value,
                            title=f"{value} by {category}"
                        )

                else:

                    st.warning(
                        "No categorical columns are available."
                    )

            # HISTOGRAM

            elif chart_type == "Histogram":

                if numeric_columns:

                    column = st.selectbox(
                        "Numeric Column",
                        numeric_columns
                    )

                    fig = px.histogram(
                        df,
                        x=column,
                        title=f"Distribution of {column}"
                    )

                else:

                    st.warning(
                        "No numeric columns are available."
                    )

            # LINE CHART

            elif chart_type == "Line Chart":

                date_columns = [
                    column
                    for column in df.columns
                    if (
                        pd.api.types.is_datetime64_any_dtype(
                            df[column]
                        )
                        or any(
                            keyword in column.lower()
                            for keyword in [
                                "date",
                                "datetime",
                                "timestamp"
                            ]
                        )
                    )
                ]

                if date_columns and numeric_columns:

                    date_column = st.selectbox(
                        "Date Column",
                        date_columns
                    )

                    value_column = st.selectbox(
                        "Value Column",
                        numeric_columns
                    )

                    chart_data = df.copy()

                    chart_data[date_column] = pd.to_datetime(
                        chart_data[date_column],
                        errors="coerce",
                        format="mixed"
                    )

                    chart_data = chart_data.dropna(
                        subset=[
                            date_column,
                            value_column
                        ]
                    )

                    chart_data = (
                        chart_data.groupby(
                            date_column
                        )[value_column]
                        .sum()
                        .reset_index()
                        .sort_values(date_column)
                    )

                    if not chart_data.empty:

                        fig = px.line(
                            chart_data,
                            x=date_column,
                            y=value_column,
                            markers=True,
                            title=f"{value_column} over time"
                        )

                    else:

                        st.warning(
                            "No valid date and numeric values available."
                        )

                else:

                    st.warning(
                        "A date column and numeric column are required."
                    )

            # CORRELATION HEATMAP

            elif chart_type == "Correlation Heatmap":

                if len(numeric_columns) >= 2:

                    correlation = df[
                        numeric_columns
                    ].corr()

                    fig = px.imshow(
                        correlation,
                        text_auto=".2f",
                        color_continuous_scale="RdBu_r",
                        zmin=-1,
                        zmax=1,
                        title="Correlation Heatmap"
                    )

                else:

                    st.warning(
                        "At least two numeric columns are required."
                    )

            if fig is not None:

                fig.update_layout(
                    template="plotly_white"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

        else:

            st.warning(
                "This dataset contains no records."
            )

    else:

        st.info(
            "Upload a dataset to generate visualizations."
        )


# --------------------------------------------------
# AUTOMATED INSIGHTS
# --------------------------------------------------

elif page == "Automated Insights":

    st.header("Automated Data Insights")

    st.caption(
        "Discover patterns, unusual values, trends, "
        "correlations, and data quality issues."
    )

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda item: (
                f"{item.name} (ID: {item.id})"
            ),
            key="insights_dataset"
        )

        records = get_dataset_records(
            selected_dataset.id
        )

        if records:

            with st.spinner(
                "Analyzing your dataset..."
            ):

                result = generate_insights(records)

            summary = result["summary"]
            insights = result["insights"]

            st.subheader(
                selected_dataset.name
            )

            st.caption(
                f"Dataset ID: {selected_dataset.id}"
            )

            # SUMMARY METRICS

            col1, col2, col3, col4, col5 = st.columns(5)

            col1.metric(
                "Total Insights",
                summary["total_insights"]
            )

            col2.metric(
                "Outliers",
                summary["outlier_insights"]
            )

            col3.metric(
                "Trends",
                summary["trend_insights"]
            )

            col4.metric(
                "Correlations",
                summary["correlation_insights"]
            )

            col5.metric(
                "Data Quality",
                summary["data_quality_insights"]
            )

            st.divider()

            # INSIGHT FILTER

            st.subheader("Analysis Results")

            category_options = {
                "All Insights": None,
                "Outliers": "outlier",
                "Trends": "trend",
                "Correlations": "correlation",
                "Data Quality": "data_quality"
            }

            selected_category = st.selectbox(
                "Filter Insights",
                list(category_options.keys())
            )

            category_filter = category_options[
                selected_category
            ]

            filtered_insights = [
                insight
                for insight in insights
                if (
                    category_filter is None
                    or insight["category"] == category_filter
                )
            ]

            if filtered_insights:

                for index, insight in enumerate(
                    filtered_insights,
                    start=1
                ):

                    severity = insight["severity"]

                    if severity == "warning":
                        severity_label = "⚠️ WARNING"
                    else:
                        severity_label = "ℹ️ INFORMATION"

                    st.markdown(
                        f"""
                        <div class="insight-card">
                            <div class="insight-category">
                                {insight['category'].replace('_', ' ')}
                                &nbsp; • &nbsp;
                                <span class="insight-{'warning' if severity == 'warning' else 'info'}">
                                    {severity_label}
                                </span>
                            </div>
                            <div class="insight-title">
                                {index}. {insight['title']}
                            </div>
                            <div class="insight-description">
                                {insight['description']}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    with st.expander(
                        f"View technical details — {insight['title']}"
                    ):

                        st.json(insight["details"])

            else:

                st.success(
                    "No insights found for this category."
                )

            st.divider()

            st.caption(
                "STATZY Automated Insights uses statistical "
                "methods. Detected patterns are observations, "
                "not proof of causation or guaranteed predictions."
            )

        else:

            st.warning(
                "This dataset contains no records."
            )

    else:

        st.info(
            "Upload a dataset first to generate automated insights."
        )


# --------------------------------------------------
# PREDICTIVE ANALYTICS
# --------------------------------------------------

elif page == "Predictive Analytics":

    st.header("Predictive Analytics")

    st.caption(
        "Forecast future numerical values using "
        "STATZY's Linear Regression model."
    )

    st.info(
        "Forecasts are estimates based on historical data. "
        "They are not guaranteed results."
    )

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda item: (
                f"{item.name} (ID: {item.id})"
            ),
            key="predictive_dataset"
        )

        records = get_dataset_records(
            selected_dataset.id
        )

        if records:

            df = pd.DataFrame(records)

            # DETECT DATE COLUMNS

            date_columns = []

            for column in df.columns:

                detected_dates = detect_datetime_column(
                    column,
                    df[column]
                )

                if detected_dates is not None:
                    date_columns.append(column)

            # DETECT NUMERIC COLUMNS

            numeric_columns = []

            for column in df.columns:

                numeric_values = pd.to_numeric(
                    df[column],
                    errors="coerce"
                )

                if numeric_values.notna().sum() > 0:
                    numeric_columns.append(column)

            st.subheader("Forecast Configuration")

            if date_columns and numeric_columns:

                col1, col2 = st.columns(2)

                with col1:

                    date_column = st.selectbox(
                        "Date Column",
                        date_columns,
                        key="predictive_date_column",
                        help="Choose the column containing dates."
                    )

                with col2:

                    target_column = st.selectbox(
                        "Target Column",
                        numeric_columns,
                        key="predictive_target_column",
                        help="Choose the numerical column to forecast."
                    )

                col3, col4 = st.columns(2)

                with col3:

                    periods = st.slider(
                        "Forecast Periods",
                        min_value=1,
                        max_value=90,
                        value=7,
                        help=(
                            "Number of future observations to forecast. "
                            "The interval depends on the detected "
                            "or estimated date frequency."
                        )
                    )

                with col4:

                    aggregation = st.selectbox(
                        "Aggregation Method",
                        ["sum", "mean"],
                        format_func=lambda value: value.title(),
                        help=(
                            "Sum adds values for each date. "
                            "Mean calculates their average."
                        )
                    )

                non_negative = st.checkbox(
                    "Prevent negative predictions",
                    value=False,
                    help=(
                        "Enable this for values that cannot be negative, "
                        "such as sales, revenue, or quantities. "
                        "Negative raw predictions will be limited to zero."
                    )
                )

                st.divider()

                if st.button(
                    "Generate Forecast",
                    type="primary",
                    use_container_width=True
                ):

                    try:

                        with st.spinner(
                            "Training forecasting model..."
                        ):

                            result = forecast_dataset(
                                records=records,
                                date_column=date_column,
                                target_column=target_column,
                                periods=periods,
                                aggregation=aggregation,
                                non_negative=non_negative
                            )

                        st.success(
                            "Forecast generated successfully!"
                        )

                        st.subheader(
                            selected_dataset.name
                        )

                        st.caption(
                            f"Dataset ID: {selected_dataset.id}"
                        )

                        # MODEL SUMMARY

                        col1, col2, col3 = st.columns(3)

                        col1.metric(
                            "Forecast Model",
                            result["model"]
                        )

                        col2.metric(
                            "Detected Trend",
                            result["trend"].title()
                        )

                        col3.metric(
                            "Historical Observations",
                            result["training_points"]
                        )

                        st.caption(
                            f"Frequency detection: "
                            f"{result['frequency_method'].title()}"
                        )

                        # WARNINGS

                        if result["warnings"]:

                            st.subheader("Forecast Warnings")

                            for warning in result["warnings"]:

                                st.warning(warning)

                        else:

                            st.success(
                                "No forecasting warnings were reported."
                            )

                        # FORECAST CHART

                        st.subheader(
                            "Historical Data vs Forecast"
                        )

                        historical_df = pd.DataFrame(
                            result["historical_data"]
                        )

                        forecast_df = pd.DataFrame(
                            result["forecast"]
                        )

                        historical_df["date"] = pd.to_datetime(
                            historical_df["date"]
                        )

                        forecast_df["date"] = pd.to_datetime(
                            forecast_df["date"]
                        )

                        fig = px.line(
                            historical_df,
                            x="date",
                            y="actual",
                            markers=True,
                            title=(
                                f"{target_column}: "
                                "Historical Values and Forecast"
                            ),
                            labels={
                                "date": "Date",
                                "actual": "Actual Value"
                            }
                        )

                        # CONNECT FORECAST TO LAST HISTORICAL VALUE

                        forecast_dates = [
                            historical_df["date"].iloc[-1]
                        ] + forecast_df["date"].tolist()

                        forecast_values = [
                            float(
                                historical_df["actual"].iloc[-1]
                            )
                        ] + forecast_df["predicted"].tolist()

                        fig.add_scatter(
                            x=forecast_dates,
                            y=forecast_values,
                            mode="lines+markers",
                            name="Forecast",
                            line=dict(dash="dash")
                        )

                        fig.update_layout(
                            template="plotly_white",
                            xaxis_title="Date",
                            yaxis_title=target_column,
                            legend_title="Data Type",
                            hovermode="x unified"
                        )

                        st.plotly_chart(
                            fig,
                            use_container_width=True
                        )

                        # FORECAST RESULTS

                        st.subheader("Forecast Results")

                        display_forecast = forecast_df[
                            [
                                "date",
                                "predicted",
                                "raw_predicted",
                                "was_limited_to_zero"
                            ]
                        ].copy()

                        display_forecast.columns = [
                            "Forecast Date",
                            "Displayed Prediction",
                            "Raw Prediction",
                            "Limited to Zero"
                        ]

                        display_forecast[
                            "Forecast Date"
                        ] = display_forecast[
                            "Forecast Date"
                        ].dt.strftime("%Y-%m-%d")

                        st.dataframe(
                            display_forecast,
                            use_container_width=True,
                            hide_index=True
                        )

                        # MODEL DETAILS

                        with st.expander(
                            "View Forecast Model Details"
                        ):

                            st.write(
                                "**Model:**",
                                result["model"]
                            )

                            st.write(
                                "**Target Column:**",
                                result["target_column"]
                            )

                            st.write(
                                "**Date Column:**",
                                result["date_column"]
                            )

                            st.write(
                                "**Aggregation:**",
                                result["aggregation"].title()
                            )

                            st.write(
                                "**Slope per Day:**",
                                result["slope_per_day"]
                            )

                            st.write(
                                "**Forecast Periods:**",
                                result["forecast_periods"]
                            )

                            st.write(
                                "**Non-negative Predictions:**",
                                result["non_negative"]
                            )

                        st.caption(
                            "STATZY uses Linear Regression as a baseline "
                            "forecasting method. Forecast reliability "
                            "depends on the amount, quality, and pattern "
                            "of historical data. Predictions should be "
                            "reviewed before making business decisions."
                        )

                    except ValueError as error:

                        st.error(
                            f"Unable to generate forecast: {error}"
                        )

                    except Exception as error:

                        st.error(
                            f"An unexpected forecasting error occurred: "
                            f"{error}"
                        )

            else:

                st.warning(
                    "This dataset needs at least one recognizable "
                    "date column and one numerical column "
                    "to use Predictive Analytics."
                )

        else:

            st.warning(
                "This dataset contains no records."
            )

    else:

        st.info(
            "Upload a dataset first to use Predictive Analytics."
        )


# --------------------------------------------------
# ADVANCED TREND ANALYSIS
# --------------------------------------------------

elif page == "Advanced Trend Analysis":

    st.header("Advanced Trend Analysis")

    st.caption(
        "Explore historical patterns, moving averages, "
        "growth rates, and period-over-period performance."
    )

    st.info(
        "Trend analysis describes patterns in historical data. "
        "It does not guarantee future performance."
    )

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda item: (
                f"{item.name} (ID: {item.id})"
            ),
            key="trends_dataset"
        )

        records = get_dataset_records(
            selected_dataset.id
        )

        if records:

            df = pd.DataFrame(records)

            # DETECT DATE COLUMNS

            date_columns = []

            for column in df.columns:

                detected_dates = detect_datetime_column(
                    column,
                    df[column]
                )

                if detected_dates is not None:
                    date_columns.append(column)

            # DETECT NUMERIC COLUMNS

            numeric_columns = []

            for column in df.columns:

                numeric_values = pd.to_numeric(
                    df[column],
                    errors="coerce"
                )

                if numeric_values.notna().sum() > 0:
                    numeric_columns.append(column)

            if date_columns and numeric_columns:

                st.subheader("Analysis Configuration")

                col1, col2 = st.columns(2)

                with col1:

                    date_column = st.selectbox(
                        "Date Column",
                        date_columns,
                        key="trends_date_column"
                    )

                with col2:

                    target_column = st.selectbox(
                        "Numerical Column",
                        numeric_columns,
                        key="trends_target_column"
                    )

                col3, col4 = st.columns(2)

                with col3:

                    moving_average_window = st.slider(
                        "Moving Average Window",
                        min_value=1,
                        max_value=30,
                        value=3,
                        help=(
                            "Number of observations used to calculate "
                            "the moving average."
                        )
                    )

                with col4:

                    comparison_periods = st.slider(
                        "Comparison Periods",
                        min_value=1,
                        max_value=10,
                        value=2,
                        help=(
                            "Number of observations compared in each "
                            "period. The latest period is compared "
                            "with the immediately preceding period."
                        )
                    )

                col5, col6 = st.columns(2)

                with col5:

                    aggregation = st.selectbox(
                        "Aggregation Method",
                        ["sum", "mean"],
                        format_func=lambda value: value.title(),
                        key="trends_aggregation",
                        help=(
                            "Sum adds values recorded on the same date. "
                            "Mean calculates their average."
                        )
                    )

                with col6:

                    stable_threshold_pct = st.number_input(
                        "Stable Trend Threshold (%)",
                        min_value=0.0,
                        max_value=100.0,
                        value=1.0,
                        step=0.5,
                        help=(
                            "Changes within this percentage range "
                            "are classified as stable."
                        )
                    )

                st.divider()

                if st.button(
                    "Analyze Trends",
                    type="primary",
                    use_container_width=True,
                    key="analyze_trends_button"
                ):

                    try:

                        with st.spinner(
                            "Analyzing historical trends..."
                        ):

                            result = analyze_trends(
                                records=records,
                                date_column=date_column,
                                target_column=target_column,
                                moving_average_window=(
                                    moving_average_window
                                ),
                                aggregation=aggregation,
                                comparison_periods=comparison_periods,
                                stable_threshold_pct=(
                                    stable_threshold_pct
                                )
                            )

                        st.success(
                            "Advanced Trend Analysis completed successfully!"
                        )

                        st.subheader(
                            selected_dataset.name
                        )

                        st.caption(
                            f"Dataset ID: {selected_dataset.id}"
                        )

                        # OVERALL TREND METRICS

                        st.subheader("Overall Trend Summary")

                        col1, col2, col3, col4 = st.columns(4)

                        col1.metric(
                            "Detected Trend",
                            result["trend"].title()
                        )

                        col2.metric(
                            "First Value",
                            f"{result['first_value']:,.2f}"
                        )

                        col3.metric(
                            "Latest Value",
                            f"{result['last_value']:,.2f}"
                        )

                        overall_change = result["percentage_change"]

                        col4.metric(
                            "Overall Change",
                            (
                                f"{overall_change:+,.2f}%"
                                if overall_change is not None
                                else "N/A"
                            )
                        )

                        st.caption(
                            f"Absolute change: "
                            f"{result['absolute_change']:+,.2f}"
                        )

                        st.divider()

                        # PERIOD COMPARISON

                        st.subheader(
                            "Period-over-Period Comparison"
                        )

                        comparison = result["period_comparison"]

                        if comparison["available"]:

                            col1, col2, col3 = st.columns(3)

                            col1.metric(
                                "Previous Period",
                                f"{comparison['previous_value']:,.2f}",
                                help=(
                                    f"{comparison['previous_period']['start']} "
                                    f"to "
                                    f"{comparison['previous_period']['end']}"
                                )
                            )

                            col2.metric(
                                "Latest Period",
                                f"{comparison['latest_value']:,.2f}",
                                help=(
                                    f"{comparison['latest_period']['start']} "
                                    f"to "
                                    f"{comparison['latest_period']['end']}"
                                )
                            )

                            period_change = comparison[
                                "percentage_change"
                            ]

                            col3.metric(
                                "Period Change",
                                (
                                    f"{period_change:+,.2f}%"
                                    if period_change is not None
                                    else "N/A"
                                )
                            )

                            st.write(
                                "**Comparison Direction:**",
                                comparison["direction"].title()
                            )

                            st.caption(
                                "The comparison uses the latest "
                                f"{comparison_periods} observations "
                                "against the preceding "
                                f"{comparison_periods} observations."
                            )

                        else:

                            st.warning(
                                "There are not enough observations "
                                "for this period comparison. "
                                "Try reducing the Comparison Periods setting."
                            )

                        st.divider()

                        # HISTORICAL DATA

                        historical_df = pd.DataFrame(
                            result["historical_data"]
                        )

                        historical_df["date"] = pd.to_datetime(
                            historical_df["date"]
                        )

                        # ACTUAL VALUES AND MOVING AVERAGE

                        st.subheader(
                            "Historical Values and Moving Average"
                        )

                        trend_fig = px.line(
                            historical_df,
                            x="date",
                            y=["actual", "moving_average"],
                            markers=True,
                            title=(
                                f"{target_column}: Actual Values "
                                "vs Moving Average"
                            ),
                            labels={
                                "date": "Date",
                                "value": target_column,
                                "variable": "Metric"
                            }
                        )

                        trend_fig.update_layout(
                            template="plotly_white",
                            hovermode="x unified",
                            legend_title="Metric"
                        )

                        st.plotly_chart(
                            trend_fig,
                            use_container_width=True
                        )

                        # GROWTH RATE CHART

                        st.subheader(
                            "Period-over-Period Growth Rate"
                        )

                        growth_df = historical_df.dropna(
                            subset=["growth_rate"]
                        ).copy()

                        if not growth_df.empty:

                            growth_fig = px.bar(
                                growth_df,
                                x="date",
                                y="growth_rate",
                                title=(
                                    f"{target_column}: Growth Rate (%)"
                                ),
                                labels={
                                    "date": "Date",
                                    "growth_rate": "Growth Rate (%)"
                                }
                            )

                            growth_fig.update_layout(
                                template="plotly_white",
                                hovermode="x unified"
                            )

                            st.plotly_chart(
                                growth_fig,
                                use_container_width=True
                            )

                        else:

                            st.info(
                                "Growth rates could not be calculated "
                                "for the available observations."
                            )

                        # HISTORICAL RESULTS TABLE

                        st.subheader(
                            "Historical Trend Data"
                        )

                        display_df = historical_df.copy()

                        display_df["date"] = display_df[
                            "date"
                        ].dt.strftime("%Y-%m-%d")

                        display_df.columns = [
                            "Date",
                            "Actual Value",
                            "Moving Average",
                            "Growth Rate (%)"
                        ]

                        st.dataframe(
                            display_df,
                            use_container_width=True,
                            hide_index=True
                        )

                        # ANALYSIS DETAILS

                        with st.expander(
                            "View Trend Analysis Details"
                        ):

                            st.write(
                                "**Date Column:**",
                                result["date_column"]
                            )

                            st.write(
                                "**Target Column:**",
                                result["target_column"]
                            )

                            st.write(
                                "**Aggregation:**",
                                result["aggregation"].title()
                            )

                            st.write(
                                "**Moving Average Window:**",
                                result["moving_average_window"]
                            )

                            st.write(
                                "**Comparison Periods:**",
                                result["comparison_periods"]
                            )

                            st.write(
                                "**Total Observations:**",
                                result["observations"]
                            )

                            st.write(
                                "**Stable Threshold:**",
                                f"{stable_threshold_pct}%"
                            )

                        st.caption(
                            "Moving averages smooth short-term fluctuations. "
                            "Growth rates compare consecutive observations. "
                            "Results depend on the quality and quantity "
                            "of historical data."
                        )

                    except ValueError as error:

                        st.error(
                            f"Unable to analyze trends: {error}"
                        )

                    except Exception as error:

                        st.error(
                            "An unexpected trend analysis error occurred: "
                            f"{error}"
                        )

            else:

                st.warning(
                    "This dataset needs at least one recognizable "
                    "date column and one numerical column "
                    "to use Advanced Trend Analysis."
                )

        else:

            st.warning(
                "This dataset contains no records."
            )

    else:

        st.info(
            "Upload a dataset first to use Advanced Trend Analysis."
        )



# --------------------------------------------------
# DATA QUALITY & CLEANING
# --------------------------------------------------

elif page == "Data Quality & Cleaning":

    st.header("Data Quality & Cleaning")

    st.caption(
        "Inspect missing values, identify duplicates, "
        "clean inconsistent text, and export improved datasets."
    )

    st.info(
        "Cleaning operations work on a separate copy. "
        "Your original uploaded dataset and database records "
        "will not be modified."
    )

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda item: (
                f"{item.name} (ID: {item.id})"
            ),
            key="cleaning_dataset"
        )

        records = get_dataset_records(
            selected_dataset.id
        )

        if records:

            original_df = pd.DataFrame(records)

            # ------------------------------------------
            # ORIGINAL DATA QUALITY REPORT
            # ------------------------------------------

            quality_report = inspect_data_quality(
                records
            )

            st.subheader("Original Data Quality Overview")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Rows",
                quality_report["total_rows"]
            )

            col2.metric(
                "Total Columns",
                quality_report["total_columns"]
            )

            col3.metric(
                "Missing Values",
                quality_report["total_missing_values"]
            )

            col4.metric(
                "Duplicate Rows",
                quality_report["duplicate_rows"]
            )

            st.divider()

            # ------------------------------------------
            # COLUMN QUALITY REPORT
            # ------------------------------------------

            st.subheader("Column Quality Report")

            column_report_df = pd.DataFrame(
                quality_report["columns"]
            )

            column_report_df.columns = [
                "Column",
                "Data Type",
                "Missing Values",
                "Missing (%)",
                "Unique Values"
            ]

            st.dataframe(
                column_report_df,
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            # ------------------------------------------
            # CLEANING CONFIGURATION
            # ------------------------------------------

            st.subheader("Cleaning Configuration")

            missing_strategies = {}

            with st.expander(
                "Configure Missing Value Handling",
                expanded=True
            ):

                st.write(
                    "Choose how STATZY should handle missing "
                    "values in each column."
                )

                for column in original_df.columns:

                    missing_count = int(
                        original_df[column].isna().sum()
                    )

                    if missing_count == 0:
                        continue

                    is_numeric = pd.api.types.is_numeric_dtype(
                        original_df[column]
                    )

                    if is_numeric:

                        options = [
                            "Keep missing values",
                            "Remove rows",
                            "Fill with mean",
                            "Fill with median",
                            "Fill with mode",
                            "Fill with zero"
                        ]

                    else:

                        options = [
                            "Keep missing values",
                            "Remove rows",
                            "Fill with mode",
                            "Fill with empty string"
                        ]

                    selected_strategy = st.selectbox(
                        f"{column} ({missing_count} missing values)",
                        options,
                        key=(
                            f"clean_strategy_"
                            f"{selected_dataset.id}_{column}"
                        )
                    )

                    strategy_mapping = {
                        "Keep missing values": "keep",
                        "Remove rows": "drop_rows",
                        "Fill with mean": "mean",
                        "Fill with median": "median",
                        "Fill with mode": "mode",
                        "Fill with zero": "zero",
                        "Fill with empty string": "empty_string"
                    }

                    missing_strategies[column] = (
                        strategy_mapping[selected_strategy]
                    )

                if quality_report["total_missing_values"] == 0:

                    st.success(
                        "No missing values were detected "
                        "in the original dataset."
                    )

            remove_duplicates = st.checkbox(
                "Remove duplicate rows",
                value=quality_report["duplicate_rows"] > 0,
                help=(
                    "Keep the first occurrence of each row "
                    "and remove subsequent duplicates."
                )
            )

            trim_whitespace = st.checkbox(
                "Trim unnecessary text whitespace",
                value=True,
                help=(
                    "Remove leading and trailing spaces "
                    "and tab characters from text values."
                )
            )

            st.divider()

            # ------------------------------------------
            # PREVIEW CLEANING
            # ------------------------------------------

            preview_key = (
                f"cleaning_preview_{selected_dataset.id}"
            )

            if st.button(
                "Preview Cleaning",
                type="primary",
                use_container_width=True,
                key="preview_cleaning_button"
            ):

                try:

                    cleaned_df = clean_dataset(
                        records=records,
                        missing_strategies=missing_strategies,
                        remove_duplicates=remove_duplicates,
                        trim_whitespace=trim_whitespace
                    )

                    st.session_state[preview_key] = (
                        cleaned_df
                    )

                    st.success(
                        "Cleaning preview generated successfully!"
                    )

                except ValueError as error:

                    st.error(
                        f"Unable to clean dataset: {error}"
                    )

                except Exception as error:

                    st.error(
                        f"Unexpected cleaning error: {error}"
                    )

            # ------------------------------------------
            # CLEANING PREVIEW RESULTS
            # ------------------------------------------

            if preview_key in st.session_state:

                cleaned_df = st.session_state[
                    preview_key
                ]

                st.divider()

                st.subheader("Before and After Comparison")

                rows_removed = (
                    len(original_df) - len(cleaned_df)
                )

                remaining_missing = int(
                    cleaned_df.isna().sum().sum()
                )

                remaining_duplicates = int(
                    cleaned_df.duplicated().sum()
                )

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Original Rows",
                    len(original_df)
                )

                col2.metric(
                    "Cleaned Rows",
                    len(cleaned_df),
                    delta=(
                        -rows_removed
                        if rows_removed > 0
                        else None
                    )
                )

                col3.metric(
                    "Remaining Missing Values",
                    remaining_missing
                )

                col4.metric(
                    "Remaining Duplicates",
                    remaining_duplicates
                )

                st.caption(
                    f"Rows removed: {rows_removed}"
                )

                # ORIGINAL PREVIEW

                st.subheader("Original Dataset Preview")

                st.dataframe(
                    original_df.head(20),
                    use_container_width=True,
                    hide_index=True
                )

                # CLEANED PREVIEW

                st.subheader("Cleaned Dataset Preview")

                st.dataframe(
                    cleaned_df.head(20),
                    use_container_width=True,
                    hide_index=True
                )

                # --------------------------------------
                # CLEANED QUALITY REPORT
                # --------------------------------------

                if not cleaned_df.empty:

                    cleaned_records = (
                        cleaned_df.to_dict(
                            orient="records"
                        )
                    )

                    cleaned_report = inspect_data_quality(
                        cleaned_records
                    )

                    st.subheader(
                        "Cleaned Data Quality Report"
                    )

                    cleaned_report_df = pd.DataFrame(
                        cleaned_report["columns"]
                    )

                    cleaned_report_df.columns = [
                        "Column",
                        "Data Type",
                        "Missing Values",
                        "Missing (%)",
                        "Unique Values"
                    ]

                    st.dataframe(
                        cleaned_report_df,
                        use_container_width=True,
                        hide_index=True
                    )

                else:

                    st.warning(
                        "All rows were removed by the selected "
                        "cleaning settings. Review your configuration "
                        "before exporting."
                    )

                st.divider()

                # --------------------------------------
                # EXPORT CLEANED DATASET
                # --------------------------------------

                st.subheader("Export Cleaned Dataset")

                st.caption(
                    "Download the cleaned copy. The original "
                    "database dataset remains unchanged."
                )

                filename_stem = Path(
                    selected_dataset.filename or selected_dataset.name
                ).stem

                col1, col2 = st.columns(2)

                with col1:

                    csv_data = cleaned_df.to_csv(
                        index=False
                    ).encode("utf-8-sig")

                    st.download_button(
                        label="Download CSV",
                        data=csv_data,
                        file_name=(
                            f"{filename_stem}_cleaned.csv"
                        ),
                        mime="text/csv",
                        use_container_width=True
                    )

                with col2:

                    excel_buffer = __import__(
                        "io"
                    ).BytesIO()

                    cleaned_df.to_excel(
                        excel_buffer,
                        index=False,
                        engine="openpyxl"
                    )

                    st.download_button(
                        label="Download Excel",
                        data=excel_buffer.getvalue(),
                        file_name=(
                            f"{filename_stem}_cleaned.xlsx"
                        ),
                        mime=(
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                        use_container_width=True
                    )

                st.caption(
                    "Exporting does not create or overwrite "
                    "a database dataset."
                )

        else:

            st.warning(
                "This dataset contains no records."
            )

    else:

        st.info(
            "Upload a dataset first to use Data Quality & Cleaning."
        )


# --------------------------------------------------
# AI-POWERED DATA INSIGHTS
# --------------------------------------------------

elif page == "AI-Powered Data Insights":

    st.header("AI-Powered Data Insights")

    st.caption(
        "Understand your data through plain-language explanations, "
        "automated recommendations, and executive summaries."
    )

    st.info(
        "STATZY uses a local, rule-based intelligence engine. "
        "No external AI API is required. Your original dataset "
        "will not be modified."
    )

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda item: (
                f"{item.name} (ID: {item.id})"
            ),
            key="ai_insights_dataset"
        )

        records = get_dataset_records(
            selected_dataset.id
        )

        if records:

            if st.button(
                "Generate AI Insights",
                type="primary",
                use_container_width=True
            ):

                try:

                    with st.spinner(
                        "Analyzing your dataset..."
                    ):

                        result = generate_ai_insights(
                            records
                        )

                    st.session_state["ai_insights_result"] = result
                    st.session_state["ai_insights_dataset_id"] = (
                        selected_dataset.id
                    )

                except Exception as error:

                    st.error(
                        f"Could not generate insights: {error}"
                    )

            result = st.session_state.get(
                "ai_insights_result"
            )

            result_dataset_id = st.session_state.get(
                "ai_insights_dataset_id"
            )

            if (
                result
                and result_dataset_id == selected_dataset.id
            ):

                st.divider()

                # EXECUTIVE SUMMARY

                st.subheader("Executive Summary")

                st.write(
                    result["executive_summary"]
                )

                # SUMMARY METRICS

                summary = result["summary"]

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Total Findings",
                    summary["total_insights"]
                )

                col2.metric(
                    "Trend Findings",
                    summary["trend_insights"]
                )

                col3.metric(
                    "Outlier Findings",
                    summary["outlier_insights"]
                )

                col4.metric(
                    "Data Quality Findings",
                    summary["data_quality_insights"]
                )

                st.divider()

                # FINDINGS

                st.subheader("Detailed Findings")

                if result["findings"]:

                    for index, finding in enumerate(
                        result["findings"],
                        start=1
                    ):

                        with st.expander(
                            f"{index}. {finding['title']}",
                            expanded=True
                        ):

                            st.caption(
                                f"Category: {finding['category']} "
                                f"| Severity: {finding['severity']}"
                            )

                            st.write(
                                finding["description"]
                            )

                            st.markdown("**What this means**")

                            st.write(
                                finding["explanation"]
                            )

                            if finding["column"]:
                                st.caption(
                                    f"Related column: {finding['column']}"
                                )

                else:

                    st.success(
                        "No notable automated findings were detected."
                    )

                st.divider()

                # RECOMMENDATIONS

                st.subheader("Business Recommendations")

                for index, item in enumerate(
                    result["recommendations"],
                    start=1
                ):

                    st.markdown(
                        f"**{index}. {item['category'].replace('_', ' ').title()}**"
                    )

                    st.write(
                        item["recommendation"]
                    )

                st.divider()

                # DATA QUALITY SUMMARY

                st.subheader("Data Quality Summary")

                quality = result["data_quality"]

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Total Rows",
                    quality["total_rows"]
                )

                col2.metric(
                    "Total Columns",
                    quality["total_columns"]
                )

                col3.metric(
                    "Missing Values",
                    quality["missing_values"]
                )

                col4.metric(
                    "Duplicate Rows",
                    quality["duplicate_rows"]
                )

                st.info(
                    quality["assessment"]
                )

                # TREND EXPLANATION

                if result["trend_explanation"]:

                    st.divider()

                    st.subheader("Trend Explanation")

                    st.write(
                        result["trend_explanation"]["explanation"]
                    )

                # FORECAST EXPLANATION

                if result["forecast_explanation"]:

                    st.divider()

                    st.subheader("Forecast Explanation")

                    st.write(
                        result["forecast_explanation"]["explanation"]
                    )

                    warnings = result["forecast_explanation"]["warnings"]

                    if warnings:

                        st.warning(
                            "Forecast warnings:\n\n"
                            + "\n".join(
                                f"- {warning}"
                                for warning in warnings
                            )
                        )

                st.divider()

                st.caption(
                    "These explanations are generated from statistical "
                    "results and predefined rules. They are intended to "
                    "support analysis, not replace professional judgment."
                )

        else:

            st.warning(
                "The selected dataset contains no records."
            )

    else:

        st.info(
            "Upload a dataset first to use AI-Powered Data Insights."
        )

# --------------------------------------------------
# REPORT GENERATION
# --------------------------------------------------

elif page == "Report Generation":

    st.header("Report Generation")

    st.write(
        "Generate downloadable PDF and Excel reports "
        "containing dataset statistics, automated findings, "
        "AI-powered explanations, and recommendations."
    )

    datasets = get_datasets()

    if datasets:

        selected_dataset = st.selectbox(
            "Select Dataset",
            datasets,
            format_func=lambda dataset: dataset.name
        )

        if selected_dataset:

            records = get_dataset_records(selected_dataset.id)

            if records:

                st.divider()

                statistics = analyze_dataset(records)

                automated_insights = generate_insights(records)

                ai_insights = generate_ai_insights(records)

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Total Records",
                    len(records)
                )

                col2.metric(
                    "Total Columns",
                    len(records[0])
                )

                col3.metric(
                    "Available Reports",
                    2
                )

                st.divider()

                st.subheader("Report Contents")

                st.markdown(
                    """
                    - Dataset information and original records
                    - Descriptive statistics
                    - Column statistics and correlations
                    - Automated analysis findings
                    - AI-powered executive summary
                    - Business recommendations
                    - Data quality summary
                    """
                )

                st.divider()

                st.subheader("Download Reports")

                try:

                    pdf_data = generate_pdf_report(
                        dataset_name=selected_dataset.name,
                        records=records,
                        statistics=statistics,
                        automated_insights=automated_insights,
                        ai_insights=ai_insights
                    )

                    excel_data = generate_excel_report(
                        dataset_name=selected_dataset.name,
                        records=records,
                        statistics=statistics,
                        automated_insights=automated_insights,
                        ai_insights=ai_insights
                    )

                    filename = Path(
                        selected_dataset.filename or selected_dataset.name
                    ).stem

                    col1, col2 = st.columns(2)

                    with col1:

                        st.download_button(
                            label="Download PDF Report",
                            data=pdf_data,
                            file_name=f"{filename}_report.pdf",
                            mime="application/pdf",
                            use_container_width=True
                        )

                    with col2:

                        st.download_button(
                            label="Download Excel Report",
                            data=excel_data,
                            file_name=f"{filename}_report.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True
                        )

                    st.success(
                        "Your PDF and Excel reports are ready!"
                    )

                except Exception as error:

                    st.error(
                        f"Unable to generate reports: {error}"
                    )

            else:

                st.warning(
                    "The selected dataset contains no records."
                )

    else:

        st.info(
            "Upload a dataset first to generate reports."
        )