
from pathlib import Path

from app.analytics.analyzer import read_dataset
from app.analytics.visualization import (
    create_bar_chart,
    create_histogram,
    create_line_chart,
    create_correlation_heatmap
)

# Load the actual Excel dataset
file_path = Path("sample_sales.xlsx")

df = read_dataset(
    file_path.read_bytes(),
    file_path.name
)

print("DATASET LOADED SUCCESSFULLY")
print(df)

# Test 1: Sales by product
bar_chart = create_bar_chart(
    df,
    "product",
    "sales"
)

bar_chart.write_html("test_bar_chart.html")
print("\nSUCCESS: Bar chart created!")

# Test 2: Quantity distribution
histogram = create_histogram(
    df,
    "quantity"
)

histogram.write_html("test_histogram.html")
print("SUCCESS: Histogram created!")

# Test 3: Sales over time
line_chart = create_line_chart(
    df,
    "date",
    "sales"
)

line_chart.write_html("test_line_chart.html")
print("SUCCESS: Line chart created!")

# Test 4: Correlation heatmap
heatmap = create_correlation_heatmap(df)

heatmap.write_html("test_correlation_heatmap.html")
print("SUCCESS: Correlation heatmap created!")

print("\nALL FOUR VISUALIZATION TESTS COMPLETED!")
