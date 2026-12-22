
import importlib
import sys
import base64
import re
from pathlib import Path
from types import SimpleNamespace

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
from app.upload import (
    upload_dataset,
    MAX_UPLOAD_SIZE_BYTES
)
from app.logging_config import configure_logging
from app.reports import generator as report_generator


logger = configure_logging("dashboard")


CHART_COLORS = [
    "#b7ef55",
    "#70c8c3",
    "#c7a8ff",
    "#f2c66d",
    "#73aaf5",
]


def apply_statzy_chart_theme(fig):
    """Apply the dashboard theme consistently to every Plotly chart."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(17,21,18,0)",
        plot_bgcolor="rgba(17,21,18,0.42)",
        font=dict(
            family="Inter, Segoe UI, Arial",
            size=13,
            color="#edf2eb"
        ),
        title=dict(
            font=dict(size=18, color="#f4f7f1"),
            x=0.02,
            xanchor="left"
        ),
        margin=dict(l=40, r=24, t=64, b=48),
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor="#111512",
            bordercolor="#3a493f",
            font=dict(size=13, color="#f4f7f1")
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=12, color="#c9d3ca")
        ),
        xaxis=dict(
            title_font=dict(size=12, color="#c9d3ca"),
            tickfont=dict(size=12, color="#aeb8b0"),
            showgrid=False,
            zeroline=False,
            linecolor="#2b352f",
            tickcolor="#2b352f"
        ),
        yaxis=dict(
            title_font=dict(size=12, color="#c9d3ca"),
            tickfont=dict(size=12, color="#aeb8b0"),
            showgrid=True,
            gridcolor="rgba(237,242,235,0.08)",
            zeroline=False,
            linecolor="#2b352f",
            tickcolor="#2b352f"
        )
    )

    for index, trace in enumerate(fig.data):
        if trace.type in ("bar", "histogram"):
            if trace.marker and trace.marker.colorscale:
                continue
            trace.marker.update(
                line=dict(width=0),
                opacity=0.92,
                color=CHART_COLORS[index % len(CHART_COLORS)]
            )
        elif trace.type == "scatter":
            trace.line = trace.line or {}
            trace.line.update(
                width=3,
                color=CHART_COLORS[index % len(CHART_COLORS)]
            )
            trace.marker = trace.marker or {}
            trace.marker.update(
                size=7,
                color=CHART_COLORS[index % len(CHART_COLORS)],
                line=dict(width=1, color="#f4f7f1")
            )

    fig.update_layout(
        coloraxis=dict(
            colorbar=dict(
                title_font=dict(size=12, color="#c9d3ca"),
                tickfont=dict(size=11, color="#c9d3ca"),
                thickness=14,
                outlinewidth=0,
                len=0.82
            )
        )
    )

    return fig


def statzy_plotly_chart(fig, **kwargs):
    return st.plotly_chart(
        apply_statzy_chart_theme(fig),
        width="stretch",
        theme=None,
        **kwargs
    )


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="STATZY DATA ANALYZER",
    page_icon=str(PROJECT_ROOT / "assets" / "statzy-mark.svg"),
    layout="wide",
    initial_sidebar_state="auto"
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown("""
<style>
    :root {
        --canvas: #090b0a;
        --surface: #111512;
        --surface-raised: #171c18;
        --surface-hover: #1b221d;
        --line: #26302a;
        --line-strong: #3b4940;
        --text: #f2f5ef;
        --muted: #9ca79f;
        --accent: #b8ed62;
        --accent-soft: rgba(184, 237, 98, 0.09);
        --accent-glow: rgba(184, 237, 98, 0.16);
    }

    .stApp {
        background:
            radial-gradient(ellipse at 78% -18%, rgba(111, 159, 79, 0.08), transparent 34rem),
            var(--canvas);
        color: var(--text);
        font-family: Inter, "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    }

    [data-testid="stHeader"] {
        height: 0;
        background: transparent;
    }

    [data-testid="stToolbar"],
    #MainMenu,
    footer {
        visibility: hidden;
    }

    .block-container {
        max-width: 1380px;
        padding: 1.1rem 2rem 3rem;
    }

    h1, h2, h3, h4 {
        color: var(--text);
        letter-spacing: -0.035em;
    }

    h1 { font-weight: 750; }
    h2, h3 { font-weight: 680; }
    p, label, li { color: #dde5dc; }

    [data-testid="stHeading"] h1,
    [data-testid="stHeading"] h2,
    [data-testid="stHeading"] h3 {
        color: var(--text);
        font-size: 30px;
        font-weight: 780;
        letter-spacing: -0.045em;
    }

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {
        color: var(--muted) !important;
        font-size: 14px;
        line-height: 1.6;
    }

    .statzy-brand {
        display: flex;
        align-items: center;
        gap: 14px;
        margin: 0 0 4px;
    }

    .statzy-brand img {
        width: 40px;
        height: 40px;
        border-radius: 10px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
    }

    .statzy-brand::after {
        content: "DATA INTELLIGENCE";
        margin-left: auto;
        align-self: flex-start;
        margin-top: 2px;
        padding: 7px 10px;
        color: var(--accent);
        background: rgba(184, 237, 98, 0.055);
        border: 1px solid rgba(184, 237, 98, 0.16);
        border-radius: 999px;
        font-size: 9px;
        font-weight: 800;
        letter-spacing: 0.16em;
        box-shadow: none;
    }

    .statzy-wordmark {
        color: var(--text);
        font-size: 24px;
        font-weight: 820;
        letter-spacing: 0.13em;
        line-height: 1.1;
    }

    .statzy-wordmark span { color: var(--accent); }

    .statzy-kicker {
        margin-top: 4px;
        color: var(--muted);
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.2em;
        text-transform: uppercase;
    }

    .statzy-subtitle {
        margin: 0 0 14px 54px;
        color: var(--muted);
        font-size: 13px;
        line-height: 1.5;
    }

    section[data-testid="stSidebar"] {
        display: flex !important;
        width: 232px !important;
        min-width: 232px !important;
        height: 100vh !important;
        visibility: visible !important;
        transform: none !important;
        background: #0d110e;
        border-right: 1px solid #252e28;
        box-shadow: none;
        overflow: hidden;
        z-index: 100;
    }

    section[data-testid="stSidebar"] > div {
        width: 232px;
        max-width: 232px;
        height: 100vh;
        min-height: 100vh;
        padding: 0.65rem 0.65rem 0.5rem;
        overflow: hidden !important;
        scrollbar-width: none;
    }

    section[data-testid="stSidebar"] > div::-webkit-scrollbar {
        display: none;
        width: 0;
        height: 0;
    }

    section[data-testid="stSidebar"] > div:first-child,
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        width: 232px !important;
        max-width: 232px !important;
        flex: 0 0 232px !important;
    }

    [data-testid="stSidebarUserContent"] {
        display: flex;
        flex-direction: column;
        width: 232px !important;
        max-width: 232px !important;
    }

    [data-testid="stSidebarCollapseButton"],
    [data-testid="collapsedControl"] {
        display: flex !important;
        opacity: 1 !important;
        visibility: visible !important;
        pointer-events: auto !important;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] {
        margin: 0.25rem 0.25rem 0 auto;
        color: #aeb8b0;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"]:hover {
        color: var(--accent);
        background: var(--accent-soft);
    }

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: var(--text);
    }

    section[data-testid="stSidebar"] [data-testid="stRadio"] {
        margin-top: 0;
    }

    section[data-testid="stSidebar"] [data-testid="stRadio"] > label {
        margin: 0 8px 4px;
        color: #7e8a81 !important;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 0.14em;
        text-transform: uppercase;
    }

    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
        position: relative;
        display: flex;
        align-items: center;
        width: 208px !important;
        max-width: 208px !important;
        min-height: 36px;
        margin: 2px 8px;
        padding: 7px 12px;
        border: 1px solid transparent;
        border-radius: 7px;
        color: #bdc7bf;
        font-size: 13px;
        font-weight: 620;
        transition: background 160ms ease, color 160ms ease, transform 160ms ease;
    }

    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div {
        display: flex;
        align-items: center;
        width: 100%;
    }

    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > span {
        display: none !important;
    }

    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p {
        width: 100%;
        margin: 0;
        white-space: nowrap;
    }

    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover {
        background: #151b17;
        border-color: #252f28;
        color: var(--text);
        transform: none;
    }

    section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {
        background: #1a231c;
        color: #dff5a9;
        font-weight: 700;
        box-shadow: none;
        border: 1px solid #354435;
    }

    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        margin: 8px 8px 0;
        padding: 8px 4px 0;
        background: transparent;
        border-top: 1px solid #252e28;
        color: #758078 !important;
        font-size: 9px;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }

    section[data-testid="stSidebar"] input[type="radio"] {
        accent-color: var(--accent);
    }

    div[data-testid="stMetric"] {
        min-height: 104px;
        padding: 17px 20px;
        position: relative;
        overflow: hidden;
        background: linear-gradient(145deg, rgba(22, 27, 23, 0.96), rgba(14, 18, 15, 0.96));
        border: 1px solid var(--line);
        border-radius: 12px;
        box-shadow: 0 8px 22px rgba(0, 0, 0, 0.10);
        transition: border-color 180ms ease, transform 180ms ease;
    }

    div[data-testid="stMetric"]::before {
        content: "";
        position: absolute;
        top: 0;
        left: 22px;
        width: 28px;
        height: 2px;
        background: var(--accent);
        box-shadow: 0 0 16px var(--accent-glow);
    }

    div[data-testid="stMetric"]:hover {
        border-color: rgba(183, 239, 85, 0.42);
        transform: translateY(-2px);
    }

    div[data-testid="stMetricLabel"] {
        color: #c7d0c8;
        font-size: 12px;
        font-weight: 780;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }

    [data-testid="stMetricLabel"] [data-testid="stMarkdownContainer"],
    [data-testid="stMetricLabel"] p {
        overflow: visible !important;
        text-overflow: clip !important;
        white-space: normal !important;
        line-height: 1.35;
    }

    div[data-testid="stMetricValue"] {
        color: #ffffff;
        font-size: 36px;
        font-weight: 780;
        letter-spacing: -0.04em;
    }

    .statzy-metric-card {
        min-height: 104px;
        margin-bottom: 10px;
        padding: 16px 18px 14px;
        position: relative;
        overflow: hidden;
        background: linear-gradient(145deg, rgba(22, 27, 23, 0.96), rgba(14, 18, 15, 0.96));
        border: 1px solid var(--line);
        border-radius: 12px;
        box-shadow: 0 8px 22px rgba(0, 0, 0, 0.10);
    }

    .statzy-metric-card::before {
        content: "";
        position: absolute;
        top: 0;
        left: 20px;
        width: 30px;
        height: 2px;
        background: var(--accent);
        box-shadow: 0 0 14px var(--accent-glow);
    }

    .statzy-metric-card span,
    .statzy-metric-card strong,
    .statzy-metric-card small {
        display: block;
    }

    .statzy-metric-card span {
        margin-bottom: 7px;
        color: #c9d3ca;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }

    .statzy-metric-card strong {
        color: #ffffff;
        font-size: 34px;
        line-height: 1;
        letter-spacing: -0.04em;
    }

    .statzy-metric-card small {
        margin-top: 8px;
        color: #98a69d;
        font-size: 11px;
        font-weight: 650;
    }

    .statzy-page-heading {
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        gap: 20px;
        margin: 0 0 16px;
    }

    .statzy-page-heading h2 {
        margin: 0;
        font-size: 26px;
        line-height: 1.15;
    }

    .statzy-page-heading p {
        margin: 7px 0 0;
        color: var(--muted);
        font-size: 14px;
    }

    .statzy-status {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        flex: 0 0 auto;
        margin-bottom: 3px;
        padding: 7px 10px;
        color: #cbd4cd;
        background: rgba(18, 24, 20, 0.72);
        border: 1px solid var(--line);
        border-radius: 999px;
        font-size: 10px;
        font-weight: 760;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }

    .statzy-status::before {
        content: "";
        width: 7px;
        height: 7px;
        background: var(--accent);
        border-radius: 50%;
        box-shadow: 0 0 12px var(--accent);
    }

    .statzy-sidebar-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        margin: 0 8px 10px;
        padding: 8px 4px 12px;
        background: transparent;
        border: 0;
        border-bottom: 1px solid #252e28;
        border-radius: 0;
    }

    .statzy-sidebar-brand img {
        width: 32px;
        height: 32px;
        border-radius: 8px;
    }

    .statzy-sidebar-brand strong {
        color: var(--text);
        font-size: 17px;
        line-height: 1;
        letter-spacing: 0.10em;
        white-space: nowrap;
    }

    .statzy-sidebar-brand span {
        color: var(--accent);
    }

    [data-testid="stDataFrame"] {
        background: var(--surface);
    }

    div[data-testid="stPlotlyChart"] {
        overflow: hidden;
        margin: 4px 0 18px;
        background: rgba(17, 22, 19, 0.88);
        border: 1px solid var(--line);
        border-radius: 12px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
    }

    div[data-testid="stSelectbox"],
    div[data-testid="stTextInput"],
    div[data-testid="stFileUploader"] {
        margin-bottom: 10px;
    }

    div[data-testid="stSelectbox"] [data-baseweb="select"] > div,
    div[data-testid="stTextInput"] input {
        background: var(--surface);
        border-color: var(--line);
        border-radius: 9px;
    }

    div[data-testid="stFileUploader"] section {
        background: var(--surface);
        border: 1px dashed #465849;
        border-radius: 13px;
    }

    div[data-testid="stFileUploader"] section button {
        min-height: 38px;
        color: #11170d !important;
        background: var(--accent) !important;
        border: 1px solid var(--accent) !important;
        border-radius: 8px;
        font-weight: 800;
    }

    div[data-testid="stSelectbox"] label,
    div[data-testid="stTextInput"] label,
    div[data-testid="stMultiSelect"] label,
    div[data-testid="stSlider"] label,
    div[data-testid="stNumberInput"] label,
    div[data-testid="stFileUploader"] label {
        color: #dce5dd !important;
        font-size: 13px;
        font-weight: 700;
    }

    div[data-testid="stSelectbox"] [data-baseweb="select"] *,
    div[data-testid="stTextInput"] input,
    div[data-testid="stNumberInput"] input {
        color: #f4f7f1 !important;
    }

    div[data-testid="stDataFrame"] {
        overflow: hidden;
        border: 1px solid var(--line);
        border-radius: 10px;
        background: rgba(17, 21, 18, 0.92);
    }

    div[data-testid="stDataFrame"] * {
        color: #edf2eb;
    }

    div[data-testid="stExpander"] {
        margin-bottom: 10px;
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 12px;
    }

    .insight-card {
        margin-bottom: 14px;
        padding: 20px;
        background: linear-gradient(145deg, #18211b, #121915);
        border: 1px solid var(--line);
        border-radius: 14px;
    }

    .insight-title {
        margin-bottom: 8px;
        color: var(--text);
        font-size: 17px;
        font-weight: 700;
    }

    .insight-description {
        color: #c4cec4;
        font-size: 14px;
        line-height: 1.65;
    }

    .insight-category {
        margin-bottom: 8px;
        color: var(--accent);
        font-size: 11px;
        font-weight: 750;
        letter-spacing: 0.1em;
        text-transform: uppercase;
    }

    .insight-warning { color: #f3c96b; font-weight: 700; }
    .insight-info { color: var(--accent); font-weight: 700; }

    div[data-testid="stButton"] button,
    div[data-testid="stDownloadButton"] button {
        min-height: 42px;
        color: #f7faf5 !important;
        background: #171e19 !important;
        border: 1px solid #3a493f !important;
        border-radius: 9px;
        font-size: 14px;
        font-weight: 760;
        letter-spacing: 0.01em;
        transition: transform 160ms ease, border-color 160ms ease, background 160ms ease;
    }

    div[data-testid="stButton"] button *,
    div[data-testid="stDownloadButton"] button *,
    div[data-testid="stFileUploader"] section button * {
        color: inherit !important;
        font-weight: inherit;
    }

    div[data-testid="stButton"] button:hover,
    div[data-testid="stDownloadButton"] button:hover {
        border-color: var(--accent);
        background: #1d261f !important;
        transform: translateY(-1px);
    }

    div[data-testid="stButton"] button[kind="primary"] {
        color: #11170d !important;
        background: var(--accent) !important;
        border-color: var(--accent) !important;
        box-shadow: 0 8px 22px rgba(183, 239, 85, 0.12);
    }

    div[data-testid="stButton"] button[kind="primary"]:hover {
        color: #0b0d09 !important;
        background: #c9ff63 !important;
        border-color: #c9ff63 !important;
    }

    div[data-testid="stButton"] button[kind="secondary"],
    div[data-testid="stDownloadButton"] button[kind="secondary"] {
        color: #f7faf5 !important;
        background: #171e19 !important;
        border-color: #3a493f !important;
    }

    div[data-testid="stAlert"] {
        padding: 0.85rem 1rem;
        border: 1px solid var(--line);
        border-radius: 11px;
    }

    div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {
        line-height: 1.6;
    }

    div[data-testid="stSpinner"] { padding: 8px 0; }

    hr {
        margin: 1.1rem 0;
        border-color: rgba(38, 48, 42, 0.82);
    }

    ::selection {
        background: rgba(184, 237, 98, 0.24);
        color: var(--text);
    }

    :focus-visible {
        outline: 2px solid rgba(184, 237, 98, 0.72) !important;
        outline-offset: 2px;
    }

    * {
        scrollbar-width: thin;
        scrollbar-color: #3a463f transparent;
    }

    *::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }

    *::-webkit-scrollbar-thumb {
        background: #3a463f;
        border-radius: 999px;
    }

    @media (max-width: 768px) {
        [data-testid="stHeader"] {
            height: 48px !important;
            background: rgba(9, 11, 10, 0.96) !important;
            border-bottom: 1px solid var(--line);
        }
        [data-testid="stToolbar"] {
            visibility: visible;
        }
        .block-container {
            width: 100%;
            max-width: 100%;
            padding: 3.5rem 0.85rem 2rem;
        }
        section[data-testid="stSidebar"] {
            position: fixed !important;
            top: 0;
            bottom: 0;
            left: 0;
            width: 228px !important;
            min-width: 228px !important;
            height: 100dvh !important;
            z-index: 1000001 !important;
            box-shadow: 12px 0 32px rgba(0, 0, 0, 0.28);
            transition: transform 180ms ease, box-shadow 180ms ease;
        }
        section[data-testid="stSidebar"][data-collapsed="true"] {
            transform: translateX(-100%) !important;
            box-shadow: none;
        }
        section[data-testid="stSidebar"][data-collapsed="false"] {
            transform: translateX(0) !important;
        }
        section[data-testid="stSidebar"] > div {
            width: 228px;
            max-width: 228px;
            height: 100dvh;
        }
        section[data-testid="stSidebar"] > div:first-child,
        section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
        [data-testid="stSidebarUserContent"] {
            width: 228px !important;
            max-width: 228px !important;
            flex-basis: 228px !important;
        }
        section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
            width: 204px !important;
            max-width: 204px !important;
        }
        [data-testid="collapsedControl"] {
            position: fixed !important;
            top: 8px;
            left: 8px;
            z-index: 1002;
        }
        .statzy-sidebar-brand {
            margin-right: 2px;
            margin-left: 2px;
        }
        .statzy-page-heading { align-items: flex-start; }
        .statzy-status { margin-top: 2px; }
        div[data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: 0.75rem; }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            flex: 1 1 calc(50% - 0.75rem) !important;
            min-width: calc(50% - 0.75rem) !important;
        }
    }

    @media (max-width: 480px) {
        .statzy-page-heading {
            flex-direction: column;
            align-items: flex-start;
            gap: 12px;
        }
        .statzy-page-heading h2 { font-size: 23px; }
        .statzy-page-heading p {
            max-width: 280px;
            font-size: 13px;
        }
        .statzy-status {
            align-self: flex-start;
        }
        .statzy-brand::after { display: none; }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            flex: 1 1 100% !important;
            min-width: 100% !important;
        }
        .statzy-wordmark { font-size: 22px; }
        .statzy-brand img { width: 38px; height: 38px; }
        .statzy-subtitle {
            max-width: 270px;
            margin-left: 52px;
            font-size: 12px;
        }
        div[data-testid="stMetric"] {
            min-height: 96px;
            padding: 16px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 30px;
        }
        div[data-testid="stPlotlyChart"] {
            margin-left: -0.25rem;
            margin-right: -0.25rem;
            border-radius: 10px;
        }
        div[data-testid="stDataFrame"] {
            width: 100%;
            overflow-x: auto;
        }
    }

    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"],
    div[data-testid="stHorizontalBlock"],
    div[data-testid="stColumn"] {
        min-width: 0;
    }

    @media (min-width: 769px) and (max-width: 1100px) {
        .block-container {
            padding-right: 1.25rem;
            padding-left: 1.25rem;
        }

        div[data-testid="stHorizontalBlock"]:has(.statzy-metric-card) {
            display: grid !important;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.75rem;
        }

        div[data-testid="stHorizontalBlock"]:has(.statzy-metric-card) > div[data-testid="stColumn"] {
            width: auto !important;
            max-width: 100% !important;
            min-width: 0 !important;
            flex: initial !important;
        }
    }

    @media (max-width: 768px) {
        section[data-testid="stSidebar"] {
            overflow-y: auto;
            overscroll-behavior: contain;
        }

        section[data-testid="stSidebar"] > div {
            overflow-x: hidden !important;
            overflow-y: auto !important;
            overscroll-behavior: contain;
        }

        section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
            min-height: 44px;
        }

        div[data-testid="stButton"] button,
        div[data-testid="stDownloadButton"] button,
        div[data-testid="stFileUploader"] section button {
            min-height: 44px;
        }
    }

    @media (min-width: 481px) and (max-width: 768px) {
        div[data-testid="stHorizontalBlock"]:has(.statzy-metric-card) {
            display: grid !important;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.75rem;
        }

        div[data-testid="stHorizontalBlock"]:has(.statzy-metric-card) > div[data-testid="stColumn"] {
            width: auto !important;
            max-width: 100% !important;
            min-width: 0 !important;
            flex: initial !important;
        }
    }

    @media (max-width: 480px) {
        .block-container {
            padding-right: 0.75rem;
            padding-left: 0.75rem;
        }

        .statzy-page-heading h2 {
            font-size: clamp(1.35rem, 6vw, 1.55rem);
        }

        .statzy-metric-card {
            min-height: 96px;
            padding: 14px 13px 12px;
        }

        .statzy-metric-card span {
            font-size: 9px;
            letter-spacing: 0.055em;
        }

        .statzy-metric-card strong {
            font-size: clamp(1.55rem, 8vw, 1.9rem);
        }

        div[data-testid="stHorizontalBlock"]:has(.statzy-metric-card) {
            display: grid !important;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.6rem;
        }

        div[data-testid="stHorizontalBlock"]:has(.statzy-metric-card) > div[data-testid="stColumn"] {
            width: auto !important;
            max-width: 100% !important;
            min-width: 0 !important;
            flex: initial !important;
        }

        div[data-testid="stPlotlyChart"] {
            max-width: 100%;
        }

        div[data-testid="stDataFrame"] {
            max-width: 100%;
        }
    }

    @media (max-width: 340px) {
        div[data-testid="stHorizontalBlock"]:has(.statzy-metric-card) {
            grid-template-columns: minmax(0, 1fr);
        }

        div[data-testid="stHorizontalBlock"]:has(.statzy-metric-card) > div[data-testid="stColumn"] {
            width: auto !important;
        }
    }

    @media (prefers-reduced-motion: reduce) {
        *,
        *::before,
        *::after {
            scroll-behavior: auto !important;
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
        }
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DATABASE FUNCTIONS
# --------------------------------------------------

@st.cache_data(ttl=60)
def _load_datasets():
    db = SessionLocal()

    try:
        datasets = db.query(Dataset).order_by(
            Dataset.id.desc()
        ).all()

        return [
            {
                "id": dataset.id,
                "name": dataset.name,
                "description": dataset.description,
                "filename": dataset.filename,
                "created_at": dataset.created_at
            }
            for dataset in datasets
        ]

    finally:
        db.close()


def get_datasets():
    return [
        SimpleNamespace(**dataset)
        for dataset in _load_datasets()
    ]


@st.cache_data(ttl=60)
def _load_dataset_records(dataset_id):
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


def get_dataset_records(dataset_id):
    return _load_dataset_records(int(dataset_id))

@st.cache_data(ttl=60)
def get_cached_statistics(records):
    return analyze_dataset(records)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    (
        '<div class="statzy-brand">'
        f'<img src="data:image/svg+xml;base64,{base64.b64encode((PROJECT_ROOT / "assets" / "statzy-mark.svg").read_bytes()).decode("ascii")}" alt="STATZY logo">'
        '<div><div class="statzy-wordmark">STAT<span>ZY</span></div>'
        '<div class="statzy-kicker">Data intelligence workspace</div></div>'
        '</div>'
    ),
    unsafe_allow_html=True
)

st.markdown(
    '<div class="statzy-subtitle">'
    'Turn raw data into clear, confident decisions.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

statzy_sidebar_icon = base64.b64encode(
    (PROJECT_ROOT / "assets" / "statzy-mark.svg").read_bytes()
).decode("ascii")

st.sidebar.markdown(
    (
        '<div class="statzy-sidebar-brand">'
        f'<img src="data:image/svg+xml;base64,{statzy_sidebar_icon}" alt="">'
        '<strong>STAT<span>ZY</span></strong>'
        '</div>'
    ),
    unsafe_allow_html=True
)

navigation_options = {
    "Overview": "Overview",
    "Datasets": "Dataset Explorer",
    "Statistics": "Statistics",
    "Visualizations": "Visualizations",
    "Insights": "Automated Insights",
    "Predictive": "Predictive Analytics",
    "Trends": "Advanced Trend Analysis",
    "Data Quality": "Data Quality & Cleaning",
    "AI Insights": "AI-Powered Data Insights",
    "Reports": "Report Generation"
}

selected_navigation = st.sidebar.radio(
    "Navigation",
    list(navigation_options.keys()),
    index=0,
    key="statzy_navigation"
)

page = navigation_options[selected_navigation]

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

    st.markdown(
        (
            '<div class="statzy-page-heading">'
            '<div><h2>Dashboard Overview</h2>'
            '<p>Monitor your datasets, track key metrics, '
            'and explore your analytics workspace.</p></div>'
            '<div class="statzy-status">Workspace live</div>'
            '</div>'
        ),
        unsafe_allow_html=True
    )

    total_datasets = len(datasets)

    # Load each dataset's records only once
    dataset_records = {
        dataset.id: get_dataset_records(dataset.id)
        for dataset in datasets
    }

    total_records = sum(
        len(records)
        for records in dataset_records.values()
    )

    total_columns = sum(
        len(records[0])
        for records in dataset_records.values()
        if records
    )

    average_records = (
        round(total_records / total_datasets, 1)
        if total_datasets > 0
        else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    metric_cards = [
        ("Total datasets", f"{total_datasets:,}", "In workspace"),
        ("Total records", f"{total_records:,}", "Across datasets"),
        ("Total columns", f"{total_columns:,}", "Available fields"),
        ("Average records", f"{average_records:,}", "Per dataset"),
    ]

    for column, (label, value, detail) in zip(
        (col1, col2, col3, col4),
        metric_cards
    ):
        with column:
            st.markdown(
                (
                    '<div class="statzy-metric-card">'
                    f'<span>{label}</span>'
                    f'<strong>{value}</strong>'
                    f'<small>{detail}</small>'
                    '</div>'
                ),
                unsafe_allow_html=True
            )

    # DATASET RECORDS CHART

    if datasets:
        dataset_chart_data = []

        for dataset in datasets:

            records = dataset_records[dataset.id]

            dataset_chart_data.append({
                "Dataset": dataset.name,
                "Records": len(records)
            })

        chart_df = pd.DataFrame(dataset_chart_data)

        chart_df = chart_df.sort_values(
            by="Records",
            ascending=True
        )

        fig = px.bar(
            chart_df,
            x="Records",
            y="Dataset",
            orientation="h",
            text="Records",
            color="Records",
            color_continuous_scale=[
                [0.0, "#263a2c"],
                [0.45, "#6a9633"],
                [1.0, "#b8f34a"]
            ],
            hover_data={
                "Dataset": True,
                "Records": True
            }
        )

        fig.update_layout(
            template="plotly_dark",
            showlegend=False,
            paper_bgcolor="rgba(18,25,21,0)",
            plot_bgcolor="rgba(18,25,21,0.38)",
            title={
                "text": "Dataset Size Comparison",
                "x": 0.025,
                "xanchor": "left",
                "font": {"size": 18, "color": "#f4f7f1"}
            },
            xaxis_title="Number of Records",
            yaxis_title="",
            coloraxis_showscale=False,
            height=max(300, min(420, len(chart_df) * 54)),
            margin=dict(l=20, r=40, t=65, b=45),
            font=dict(
                family="Inter, Segoe UI, Arial",
                size=13,
                color="#edf2eb"
            ),
            hoverlabel=dict(
                font_size=13
            ),
            xaxis=dict(
                showgrid=True,
                gridcolor="rgba(255,255,255,0.10)",
                zeroline=False
            ),
            yaxis=dict(
                showgrid=False,
                automargin=True
            )
        )

        fig.update_traces(
            textposition="outside",
            cliponaxis=False,
            marker_line_width=0,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Records: %{x:,}"
                "<extra></extra>"
            )
        )

        statzy_plotly_chart(fig)

    st.subheader("Recent Datasets")

    if datasets:

        dataset_table = pd.DataFrame([
            {
                "ID": dataset.id,
                "Dataset Name": dataset.name,
                "Filename": dataset.filename,
                "Records": len(dataset_records[dataset.id]),
                "Created": str(dataset.created_at)
            }
            for dataset in datasets
        ])

        st.dataframe(
            dataset_table,
            width="stretch",
            hide_index=True
        )

    else:
        st.info(
            "Your analytics workspace is ready! "
            "You haven't uploaded any datasets yet. "
            "Go to **Dataset Explorer** to upload your first CSV or Excel file "
            "and start exploring your data."
        )


# --------------------------------------------------
# DATASET EXPLORER
# --------------------------------------------------

elif page == "Dataset Explorer":

    st.header("Dataset Explorer")

    st.caption(
        "Upload, manage, search, filter, and preview "
        "your datasets in one place."
    )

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

        max_size_mb = MAX_UPLOAD_SIZE_BYTES / (1024 * 1024)

        if uploaded_file.size > MAX_UPLOAD_SIZE_BYTES:
            st.error(
                f"File is too large. The maximum allowed size is "
                f"{max_size_mb:.0f} MB."
            )

        elif st.button(
            "Upload Dataset",
            type="primary",
            width="stretch"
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

                _load_datasets.clear()
                _load_dataset_records.clear()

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

            except (ValueError, UnicodeDecodeError) as error:

                db.rollback()

                st.error(
                    f"Upload failed: {error}"
                )

            except Exception:

                db.rollback()

                logger.exception(
                    "Unexpected dashboard dataset upload error"
                )

                st.error(
                    "An unexpected error occurred during upload. "
                    "Please check the application logs."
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

            st.subheader(selected_dataset.name)

            total_missing = int(df.isna().sum().sum())
            total_duplicates = int(df.duplicated().sum())

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total Records", f"{len(df):,}")
            col2.metric("Total Columns", f"{len(df.columns):,}")

            col3.metric(
                "Missing Values",
                f"{total_missing:,}",
                help="Total number of empty cells."
            )

            col4.metric(
                "Duplicate Rows",
                f"{total_duplicates:,}",
                help="Number of completely duplicated rows."
            )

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

            st.subheader("Interactive Dataset Preview")

            # SEARCH
            search_query = st.text_input(
                "Search all columns",
                placeholder="Enter a value to search...",
                key=f"dataset_search_{selected_dataset.id}"
            )

            # FILTER
            filter_col1, filter_col2 = st.columns(2)

            with filter_col1:
                filter_column = st.selectbox(
                    "Filter by column",
                    ["All columns"] + df.columns.tolist(),
                    key=f"dataset_filter_column_{selected_dataset.id}"
                )

            with filter_col2:
                filter_value = st.text_input(
                    "Filter value",
                    placeholder="Enter filter value...",
                    key=f"dataset_filter_value_{selected_dataset.id}"
                )

            # CREATE DISPLAY COPY
            display_df = df.copy()

            # APPLY SEARCH
            if search_query.strip():
                search_mask = display_df.astype(str).apply(
                    lambda column: column.str.contains(
                        search_query,
                        case=False,
                        na=False,
                        regex=False
                    )
                ).any(axis=1)

                display_df = display_df[search_mask]

            # APPLY COLUMN FILTER
            if filter_value.strip():
                if filter_column == "All columns":
                    filter_mask = display_df.astype(str).apply(
                        lambda column: column.str.contains(
                            filter_value,
                            case=False,
                            na=False,
                            regex=False
                        )
                    ).any(axis=1)
                else:
                    filter_mask = display_df[filter_column].astype(
                        str
                    ).str.contains(
                        filter_value,
                        case=False,
                        na=False,
                        regex=False
                    )

                display_df = display_df[filter_mask]

            st.caption(
                f"Showing {len(display_df):,} of {len(df):,} records"
            )

            # PAGINATION
            page_size = st.selectbox(
                "Rows per page",
                [10, 25, 50, 100],
                index=0,
                key=f"dataset_page_size_{selected_dataset.id}"
            )

            total_pages = max(
                1,
                (len(display_df) + page_size - 1) // page_size
            )

            current_page = st.selectbox(
                "Page",
                options=list(range(1, total_pages + 1)),
                format_func=lambda page: (
                    f"Page {page} of {total_pages}"
                ),
                key=f"dataset_current_page_{selected_dataset.id}"
            )

            start_index = (current_page - 1) * page_size
            end_index = start_index + page_size

            paginated_df = display_df.iloc[
                start_index:end_index
            ]

            st.dataframe(
                paginated_df,
                width="stretch",
                hide_index=True
            )

        else:

            st.warning(
                "The selected dataset is empty. "
                "Upload or select a dataset containing records "
                "to preview, search, and filter your data."
            )
    else:

        st.info(
            "Your dataset workspace is empty. "
            "Upload a CSV or Excel file using the uploader above "
            "to begin exploring and analyzing your data."
        )


# --------------------------------------------------
# STATISTICS
# --------------------------------------------------

elif page == "Statistics":

    st.header("Statistical Analysis")

    st.caption(
        "Explore descriptive statistics, column summaries, "
        "and relationships between numerical variables."
    )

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

            statistics = get_cached_statistics(records)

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
                    aspect="auto",
                    title="Correlation Matrix",
                    labels={
                        "color": "Correlation"
                    }
                )

                fig.update_layout(
                    template="plotly_white",
                    title={
                        "text": "Correlation Matrix",
                        "x": 0.5,
                        "xanchor": "center"
                    },
                    height=max(
                        400,
                        len(correlation_df.columns) * 65
                    ),
                    margin=dict(
                        l=50,
                        r=50,
                        t=80,
                        b=50
                    ),
                    font=dict(
                        family="Arial",
                        size=13
                    ),
                    coloraxis_colorbar=dict(
                        title="Correlation",
                        thickness=15,
                        len=0.85
                    )
                )

                fig.update_traces(
                    hovertemplate=(
                        "Column: %{x}<br>"
                        "Compared with: %{y}<br>"
                        "Correlation: %{z:.3f}"
                        "<extra></extra>"
                    ),
                    xgap=2,
                    ygap=2
                )

                statzy_plotly_chart(fig)

            else:

                st.info(
                    "At least two numeric columns are required "
                    "for correlation analysis."
                )

        else:

            st.warning(
                "The selected dataset has no records to inspect or clean. "
                "Upload or select a dataset containing records "
                "to begin checking missing values, duplicates, "
                "and data quality issues."
            )

    else:

        st.info(
            "No datasets available for statistical analysis yet. "
            "Visit **Dataset Explorer** to upload a CSV or Excel file "
            "before exploring descriptive statistics and correlations."
        )

# --------------------------------------------------
# VISUALIZATIONS
# --------------------------------------------------

elif page == "Visualizations":

    st.header("Interactive Data Visualizations")

    st.caption(
        "Turn your data into interactive charts "
        "to discover patterns and trends."
    )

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
                            text="count",
                            color=category,
                            color_discrete_sequence=(
                                px.colors.qualitative.Set2
                            ),
                            title=f"Record Count by {category}",
                            labels={
                                category: category,
                                "count": "Number of Records"
                            }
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
                            text=value,
                            color=category,
                            color_discrete_sequence=(
                                px.colors.qualitative.Set2
                            ),
                            title=f"{value} by {category}"
                        )

                    fig.update_layout(
                        template="plotly_dark",
                        showlegend=False,
                        title={
                            "x": 0.02,
                            "xanchor": "left"
                        },
                        height=450,
                        margin=dict(
                            l=40,
                            r=30,
                            t=70,
                            b=90
                        ),
                        font=dict(
                            family="Arial",
                            size=13
                        ),
                        xaxis=dict(
                            title=category,
                            tickangle=-35,
                            showgrid=False
                        ),
                        yaxis=dict(
                            title=(
                                "Number of Records"
                                if value == "Record Count"
                                else value
                            ),
                            showgrid=True,
                            gridcolor="rgba(255,255,255,0.10)",
                            zeroline=False
                        )
                    )

                    fig.update_traces(
                        textposition="outside",
                        cliponaxis=False,
                        marker_line_width=0,
                        hoverlabel=dict(
                            font_size=13
                        )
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
                        nbins=20,
                        title=f"Distribution of {column}",
                        labels={
                            column: column,
                            "count": "Frequency"
                        },
                        color_discrete_sequence=["#4C9BE8"],
                        opacity=0.85
                    )

                    fig.update_layout(
                        template="plotly_dark",
                        title={
                            "x": 0.02,
                            "xanchor": "left"
                        },
                        height=450,
                        margin=dict(
                            l=40,
                            r=30,
                            t=70,
                            b=50
                        ),
                        font=dict(
                            family="Arial",
                            size=13
                        ),
                        xaxis=dict(
                            title=column,
                            showgrid=False
                        ),
                        yaxis=dict(
                            title="Frequency",
                            showgrid=True,
                            gridcolor="rgba(255,255,255,0.10)",
                            zeroline=False
                        ),
                        bargap=0.08,
                        hovermode="x"
                    )

                    fig.update_traces(
                        marker_line_width=0,
                        hovertemplate=(
                            f"{column}: %{{x}}<br>"
                            "Frequency: %{y}"
                            "<extra></extra>"
                        )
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
                            title=f"{value_column} Over Time",
                            color_discrete_sequence=["#4C9BE8"],
                            labels={
                                date_column: "Date",
                                value_column: value_column
                            }
                        )

                        fig.update_layout(
                            template="plotly_dark",
                            title={
                                "x": 0.02,
                                "xanchor": "left"
                            },
                            height=450,
                            margin=dict(
                                l=40,
                                r=30,
                                t=70,
                                b=50
                            ),
                            font=dict(
                                family="Arial",
                                size=13
                            ),
                            hovermode="x unified",
                            xaxis=dict(
                                title="Date",
                                showgrid=False
                            ),
                            yaxis=dict(
                                title=value_column,
                                showgrid=True,
                                gridcolor="rgba(255,255,255,0.10)",
                                zeroline=False
                            )
                        )

                        fig.update_traces(
                            line=dict(width=3),
                            marker=dict(
                                size=8,
                                line=dict(width=1)
                            ),
                            hovertemplate=(
                                "Date: %{x|%b %d, %Y}<br>"
                                f"{value_column}: %{{y:,.2f}}"
                                "<extra></extra>"
                            )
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
                        aspect="auto",
                        title="Correlation Heatmap"
                    )

                    fig.update_layout(
                        template="plotly_dark",
                        title={
                            "x": 0.02,
                            "xanchor": "left"
                        },
                        height=max(
                            450,
                            len(numeric_columns) * 100
                        ),
                        margin=dict(
                            l=80,
                            r=40,
                            t=80,
                            b=80
                        ),
                        font=dict(
                            family="Arial",
                            size=13
                        ),
                        coloraxis_colorbar=dict(
                            title="Correlation",
                            thickness=18,
                            len=0.85
                        ),
                        xaxis=dict(
                            title="",
                            side="bottom"
                        ),
                        yaxis=dict(
                            title="",
                            autorange="reversed"
                        )
                    )

                    fig.update_traces(
                        hovertemplate=(
                            "Column X: %{x}<br>"
                            "Column Y: %{y}<br>"
                            "Correlation: %{z:.2f}"
                            "<extra></extra>"
                        )
                    )

                else:

                    st.warning(
                        "At least two numeric columns are required."
                    )

            if fig is not None:

                statzy_plotly_chart(fig)

        else:

            st.warning(
                "The selected dataset is empty. "
                "Upload a dataset containing records to start "
                "creating interactive visualizations."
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
                "This dataset has no records to analyze. "
                "Please select a dataset containing data "
                "to generate automated insights."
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
                    width="stretch"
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

                        statzy_plotly_chart(fig)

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
                            width="stretch",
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

                        logger.exception("Unexpected dashboard forecasting error")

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
                "The selected dataset contains no historical records. "
                "Upload or select a dataset with valid records "
                "before generating a forecast."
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
                    width="stretch",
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

                        statzy_plotly_chart(trend_fig)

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

                            statzy_plotly_chart(growth_fig)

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
                            width="stretch",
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

                        logger.exception("Unexpected dashboard trend analysis error")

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
                "The selected dataset has no records to inspect or clean. "
                "Upload or select a dataset containing records "
                "to check missing values, duplicates, "
                "and data quality issues."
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
                width="stretch",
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
                width="stretch",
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

                    logger.exception("Unexpected dashboard dataset cleaning error")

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
                    width="stretch",
                    hide_index=True
                )

                # CLEANED PREVIEW

                st.subheader("Cleaned Dataset Preview")

                st.dataframe(
                    cleaned_df.head(20),
                    width="stretch",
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
                        width="stretch",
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
                        width="stretch"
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
                        width="stretch"
                    )

                st.caption(
                    "Exporting does not create or overwrite "
                    "a database dataset."
                )

        else:

            st.warning(
                "The selected dataset has no historical records "
                "to analyze. Upload or select a dataset containing "
                "records to explore trends and growth patterns."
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
                width="stretch"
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

                    logger.exception("Unexpected dashboard AI insights error")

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
                "The selected dataset has no records to analyze. "
                "Select a dataset containing data to generate "
                "plain-language explanations, recommendations, "
                "and an executive summary."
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
        "Generate polished PDF and Excel reports with "
        "dataset summaries, statistics, findings, and recommendations."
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

                statistics = get_cached_statistics(records)

                automated_insights = generate_insights(records)

                report_df = pd.DataFrame(records)
                report_date_columns = [
                    column
                    for column in report_df.columns
                    if detect_datetime_column(
                        column,
                        report_df[column]
                    ) is not None
                ]
                report_numeric_columns = [
                    column
                    for column in report_df.columns
                    if column not in report_date_columns
                    and pd.to_numeric(
                        report_df[column],
                        errors="coerce"
                    ).notna().any()
                ]

                trend_result = None
                forecast_result = None

                with st.expander(
                    "Optional time-series analysis",
                    expanded=False
                ):
                    if report_date_columns and report_numeric_columns:
                        report_date_column = st.selectbox(
                            "Date column",
                            report_date_columns,
                            key=f"report_date_{selected_dataset.id}"
                        )
                        report_target_column = st.selectbox(
                            "Value column",
                            report_numeric_columns,
                            key=f"report_target_{selected_dataset.id}"
                        )
                        report_aggregation = st.selectbox(
                            "Aggregation by date",
                            ["sum", "mean"],
                            key=f"report_aggregation_{selected_dataset.id}"
                        )
                        include_trend = st.checkbox(
                            "Include historical trend analysis",
                            key=f"report_include_trend_{selected_dataset.id}"
                        )
                        include_forecast = st.checkbox(
                            "Include forecast",
                            key=f"report_include_forecast_{selected_dataset.id}"
                        )

                        if include_trend:
                            try:
                                trend_result = analyze_trends(
                                    records,
                                    date_column=report_date_column,
                                    target_column=report_target_column,
                                    aggregation=report_aggregation
                                )
                            except ValueError as error:
                                st.warning(
                                    f"Trend analysis was omitted: {error}"
                                )

                        if include_forecast:
                            forecast_periods = st.slider(
                                "Forecast periods",
                                min_value=1,
                                max_value=30,
                                value=7,
                                key=f"report_forecast_periods_{selected_dataset.id}"
                            )
                            non_negative_forecast = st.checkbox(
                                "Limit predictions to zero or above",
                                value=False,
                                key=f"report_non_negative_{selected_dataset.id}"
                            )
                            try:
                                forecast_result = forecast_dataset(
                                    records,
                                    date_column=report_date_column,
                                    target_column=report_target_column,
                                    periods=forecast_periods,
                                    aggregation=report_aggregation,
                                    non_negative=non_negative_forecast
                                )
                            except ValueError as error:
                                st.warning(
                                    f"Forecast was omitted: {error}"
                                )
                    else:
                        st.info(
                            "This dataset needs a recognizable date column "
                            "and a numeric column for trend or forecast sections."
                        )

                ai_insights = generate_ai_insights(
                    records,
                    forecast_result=forecast_result,
                    trend_result=trend_result
                )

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

                report_contents = [
                    "Dataset overview and a readable PDF data preview",
                    "Complete original records in the Excel workbook",
                    "Executive summary and insight-category breakdown",
                    "Column-level descriptive statistics and correlations",
                    "Finding severity, affected columns, and evidence",
                    "Data-quality summary and actionable recommendations",
                ]
                if trend_result:
                    report_contents.append(
                        "Historical trend metrics and observation history"
                    )
                if forecast_result:
                    report_contents.append(
                        "Forecast values, assumptions, and model warnings"
                    )
                st.markdown("\n".join(
                    f"- {item}"
                    for item in report_contents
                ))

                st.divider()

                st.subheader("Download Reports")

                try:

                    importlib.reload(report_generator)

                    pdf_data = report_generator.generate_pdf_report(
                        dataset_name=selected_dataset.name,
                        records=records,
                        statistics=statistics,
                        automated_insights=automated_insights,
                        ai_insights=ai_insights,
                        trend_result=trend_result,
                        forecast_result=forecast_result
                    )

                    excel_data = report_generator.generate_excel_report(
                        dataset_name=selected_dataset.name,
                        records=records,
                        statistics=statistics,
                        automated_insights=automated_insights,
                        ai_insights=ai_insights,
                        trend_result=trend_result,
                        forecast_result=forecast_result
                    )

                    filename = Path(
                        selected_dataset.filename or selected_dataset.name
                    ).stem
                    filename = re.sub(
                        r"[^\w.-]+",
                        "_",
                        filename,
                        flags=re.UNICODE
                    ).strip("._-")
                    filename = filename or "dataset"

                    col1, col2 = st.columns(2)

                    with col1:

                        st.download_button(
                            label="Download PDF Report",
                            data=pdf_data,
                            file_name=f"{filename}_report.pdf",
                            mime="application/pdf",
                            width="stretch"
                        )

                    with col2:

                        st.download_button(
                            label="Download Excel Report",
                            data=excel_data,
                            file_name=f"{filename}_report.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            width="stretch"
                        )

                    st.success(
                        "Your PDF and Excel reports are ready!"
                    )

                except Exception as error:

                    logger.exception("Unexpected dashboard report generation error")

                    st.error(
                        f"Unable to generate reports: {error}"
                    )

            else:

                st.warning(
                    "The selected dataset has no records to include "
                    "in a report. Select a dataset containing data "
                    "to generate downloadable PDF and Excel reports."
                )

    else:

        st.info(
            "Upload a dataset first to generate reports."
        )