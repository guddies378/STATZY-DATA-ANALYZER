
import pandas as pd
import plotly.express as px


def create_bar_chart(df, category_column, value_column=None):
    """Create a bar chart for categorical data."""

    if category_column not in df.columns:
        raise ValueError("Category column not found.")

    if value_column and value_column not in df.columns:
        raise ValueError("Value column not found.")

    if value_column:
        chart_data = (
            df.groupby(category_column, dropna=False)[value_column]
            .sum()
            .reset_index()
        )

        fig = px.bar(
            chart_data,
            x=category_column,
            y=value_column,
            title=f"{value_column} by {category_column}",
            labels={
                category_column: category_column.title(),
                value_column: value_column.title()
            }
        )
    else:
        chart_data = (
            df[category_column]
            .fillna("Missing")
            .value_counts()
            .reset_index()
        )

        chart_data.columns = [category_column, "count"]

        fig = px.bar(
            chart_data,
            x=category_column,
            y="count",
            title=f"Count by {category_column}"
        )

    fig.update_layout(
        template="plotly_white",
        xaxis_title=category_column.title(),
        yaxis_title=value_column.title() if value_column else "Count"
    )

    return fig


def create_histogram(df, column):
    """Create a histogram for numeric data."""

    if column not in df.columns:
        raise ValueError("Column not found.")

    if not pd.api.types.is_numeric_dtype(df[column]):
        raise ValueError("Histogram requires a numeric column.")

    fig = px.histogram(
        df,
        x=column,
        title=f"Distribution of {column}",
        labels={column: column.title()}
    )

    fig.update_layout(template="plotly_white")

    return fig


def create_line_chart(df, date_column, value_column):
    """Create a time-series line chart."""

    if date_column not in df.columns:
        raise ValueError("Date column not found.")

    if value_column not in df.columns:
        raise ValueError("Value column not found.")

    chart_data = df.copy()

    chart_data[date_column] = pd.to_datetime(
        chart_data[date_column],
        format="mixed",
        errors="coerce"
    )

    chart_data[value_column] = pd.to_numeric(
        chart_data[value_column],
        errors="coerce"
    )

    chart_data = chart_data.dropna(
        subset=[date_column, value_column]
    )

    if chart_data.empty:
        raise ValueError("No valid date and numeric values available.")

    chart_data = (
        chart_data.groupby(date_column)[value_column]
        .sum()
        .reset_index()
        .sort_values(date_column)
    )

    fig = px.line(
        chart_data,
        x=date_column,
        y=value_column,
        markers=True,
        title=f"{value_column} over time"
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title=date_column.title(),
        yaxis_title=value_column.title()
    )

    return fig


def create_correlation_heatmap(df):
    """Create a heatmap of numeric column correlations."""

    numeric_df = df.select_dtypes(include="number")

    if len(numeric_df.columns) < 2:
        raise ValueError(
            "At least two numeric columns are required."
        )

    correlation_matrix = numeric_df.corr()

    fig = px.imshow(
        correlation_matrix,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Correlation Heatmap"
    )

    fig.update_layout(template="plotly_white")

    return fig
