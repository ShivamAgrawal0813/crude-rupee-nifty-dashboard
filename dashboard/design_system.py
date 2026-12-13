"""Institutional investment intelligence design tokens, typography, and safe HTML rendering."""

from __future__ import annotations

import html
import streamlit as st

COLORS = {
    "bg": "#0F131A",
    "surface": "#161B24",
    "surface_inset": "#1C2330",
    "border": "#262F3F",
    "border_strong": "#334056",
    "grid": "rgba(154, 165, 181, 0.14)",
    "text_primary": "#F3F5F8",
    "text_secondary": "#B4BECB",
    "text_muted": "#8491A4",
    "accent": "#2EA89C",
    "positive": "#3FB68B",
    "negative": "#D96B6B",
    "warning": "#D99B38",
    "blue_series": "#6495ED",
    "slate_series": "#9AA5B5",
}

BADGE_STYLES = {
    "HIGH RELEVANCE": ("rgba(63, 182, 139, 0.14)", "#3FB68B", "rgba(63, 182, 139, 0.35)"),
    "HIGH ALIGNMENT": ("rgba(46, 168, 156, 0.14)", "#2EA89C", "rgba(46, 168, 156, 0.35)"),
    "MEDIUM RELEVANCE": ("rgba(100, 149, 237, 0.14)", "#8BB0F3", "rgba(100, 149, 237, 0.35)"),
    "CONTEXT": ("rgba(154, 165, 181, 0.12)", "#B4BECB", "rgba(154, 165, 181, 0.28)"),
    "CAUTION": ("rgba(217, 155, 56, 0.14)", "#D99B38", "rgba(217, 155, 56, 0.35)"),
}


def render_html(markup: str) -> None:
    """Strip leading indentation on every line so CommonMark never parses HTML as a code block."""
    compact = "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


def status_badge_html(label: str) -> str:
    """Return an inline restrained status pill with guaranteed readable contrast."""
    bg, fg, bd = BADGE_STYLES.get(label, BADGE_STYLES["CONTEXT"])
    return (
        f'<span style="display:inline-block;padding:2px 8px;border-radius:4px;'
        f'background:{bg};color:{fg};border:1px solid {bd};'
        f'font-size:11px;font-weight:600;letter-spacing:0.04em;white-space:nowrap;">'
        f'{html.escape(label)}</span>'
    )


def get_app_css() -> str:
    """Return global institutional terminal CSS with strict 1280px max width and typography hierarchy."""
    return """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    :root { color-scheme: dark; }

    html, body, .stApp, [data-testid="stAppViewContainer"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
        background-color: #0F131A !important;
        color: #F3F5F8 !important;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
        border-bottom: none !important;
        height: 2.2rem !important;
    }

    [data-testid="stHeader"] button, [data-testid="stHeader"] span {
        color: #8491A4 !important;
    }

    .block-container {
        max-width: 1280px !important;
        padding-top: 2.6rem !important;
        padding-bottom: 3.5rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        margin: 0 auto !important;
    }

    /* Typography hierarchy — restrained weights, tabular numerals */
    .stApp h1, [data-testid="stMarkdownContainer"] h1 {
        font-size: 32px !important;
        line-height: 1.2 !important;
        font-weight: 600 !important;
        color: #F3F5F8 !important;
        letter-spacing: -0.02em !important;
        margin: 0 !important;
    }

    .stApp h2, [data-testid="stMarkdownContainer"] h2 {
        font-size: 22px !important;
        line-height: 1.3 !important;
        font-weight: 600 !important;
        color: #F3F5F8 !important;
        letter-spacing: -0.015em !important;
        margin: 0 !important;
    }

    .stApp h3, [data-testid="stMarkdownContainer"] h3 {
        font-size: 16px !important;
        line-height: 1.35 !important;
        font-weight: 600 !important;
        color: #F3F5F8 !important;
        margin: 0 !important;
    }

    .stApp p, .stApp li,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {
        font-size: 14px;
        line-height: 1.55;
        color: #B4BECB;
    }

    .tabular { font-variant-numeric: tabular-nums; }

    /* Global Top Header Shell */
    .shell-header {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: flex-end;
        gap: 1rem;
        padding-bottom: 1rem;
        margin-bottom: 1.15rem;
        border-bottom: 1px solid #262F3F;
    }

    .shell-kicker {
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.1em;
        color: #2EA89C;
        margin-bottom: 4px;
    }

    .shell-title {
        font-size: 20px;
        font-weight: 600;
        color: #F3F5F8;
        letter-spacing: -0.01em;
    }

    .shell-meta-grid {
        display: flex;
        flex-wrap: wrap;
        gap: 1.5rem;
    }

    .shell-meta-item {
        display: flex;
        flex-direction: column;
    }

    .shell-meta-label {
        font-size: 11px;
        color: #8491A4;
        font-weight: 500;
    }

    .shell-meta-val {
        font-size: 13px;
        color: #F3F5F8;
        font-weight: 500;
        font-variant-numeric: tabular-nums;
    }

    /* Navigation tabs (Streamlit segmented_control polish) */
    div[data-baseweb="button-group"] {
        background-color: #161B24 !important;
        border: 1px solid #262F3F !important;
        border-radius: 6px !important;
        padding: 3px !important;
    }

    /* Hero Executive Finding (borderless editorial block, zero boxed bloat) */
    .exec-hero {
        padding: 1.1rem 0 1.35rem 0;
        border-bottom: 1px solid #262F3F;
        margin-bottom: 1.35rem;
    }

    .exec-headline {
        font-size: 32px;
        font-weight: 600;
        line-height: 1.2;
        color: #F3F5F8;
        letter-spacing: -0.02em;
        max-width: 880px;
        margin: 0 0 0.55rem 0;
    }

    .exec-qual {
        font-size: 13px;
        color: #8491A4;
        margin: 0 0 0.55rem 0;
    }

    .exec-sowhat {
        font-size: 15px;
        color: #B4BECB;
        max-width: 860px;
        margin: 0;
        line-height: 1.5;
    }

    /* 4-column Restrained Analytical KPI Strip */
    .kpi-strip {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 1px;
        background-color: #262F3F;
        border: 1px solid #262F3F;
        border-radius: 6px;
        overflow: hidden;
        margin-bottom: 1.85rem;
    }

    .kpi-cell {
        background-color: #161B24;
        padding: 1rem 1.15rem;
        display: flex;
        flex-direction: column;
        gap: 0.3rem;
    }

    .kpi-cell-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.4rem;
    }

    .kpi-cell-label {
        font-size: 12px;
        font-weight: 600;
        color: #B4BECB;
        letter-spacing: 0.03em;
    }

    .kpi-cell-val {
        font-size: 30px;
        font-weight: 600;
        font-variant-numeric: tabular-nums;
        line-height: 1.15;
    }

    .kpi-cell-period {
        font-size: 12px;
        color: #8491A4;
    }

    .kpi-cell-interp {
        font-size: 13px;
        color: #B4BECB;
        line-height: 1.38;
    }

    .kpi-cell-why {
        font-size: 12px;
        color: #9AA5B5;
        line-height: 1.38;
        margin-top: 0.15rem;
        padding-top: 0.35rem;
        border-top: 1px solid #222B3A;
    }

    /* Compact Plain-English Guide Grid */
    .guide-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.75rem;
        margin: 0.55rem 0 1.45rem 0;
    }

    .guide-item {
        background-color: #161B24;
        border: 1px solid #262F3F;
        border-radius: 6px;
        padding: 0.8rem 0.95rem;
    }

    .guide-term {
        font-size: 13px;
        font-weight: 600;
        color: #F3F5F8;
        margin-bottom: 0.25rem;
    }

    .guide-desc {
        font-size: 12.5px;
        color: #B4BECB;
        line-height: 1.45;
    }

    /* Filter-Dynamic 3-Part Chart Explanation Strip */
    .chart-explain {
        background-color: #161B24;
        border: 1px solid #262F3F;
        border-left: 3px solid #2EA89C;
        border-radius: 0 6px 6px 0;
        padding: 0.75rem 1rem;
        margin: 0.45rem 0 1.25rem 0;
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.9rem;
    }

    .chart-explain-col {
        display: flex;
        flex-direction: column;
        gap: 0.2rem;
    }

    .chart-explain-head {
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.04em;
        color: #2EA89C;
        text-transform: uppercase;
    }

    .chart-explain-body {
        font-size: 13px;
        color: #B4BECB;
        line-height: 1.45;
    }

    /* Presentation Walkthrough Steps */
    .present-list {
        border-top: 1px solid #262F3F;
        margin-top: 0.5rem;
        margin-bottom: 1.35rem;
    }

    .present-row {
        display: grid;
        grid-template-columns: 36px minmax(0, 1fr);
        gap: 0.9rem;
        align-items: start;
        padding: 0.75rem 0.25rem;
        border-bottom: 1px solid #262F3F;
    }

    .present-num {
        font-size: 13px;
        font-weight: 600;
        color: #2EA89C;
        font-variant-numeric: tabular-nums;
        padding-top: 2px;
    }

    .present-title {
        font-size: 14px;
        font-weight: 600;
        color: #F3F5F8;
        margin-bottom: 0.2rem;
    }

    .present-say {
        font-size: 13px;
        color: #B4BECB;
        line-height: 1.48;
    }

    /* Readable Historical Stress Episode Card */
    .episode-card {
        background-color: #161B24;
        border: 1px solid #262F3F;
        border-radius: 6px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.55rem;
    }

    .episode-top {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: baseline;
        gap: 0.5rem;
        margin-bottom: 0.35rem;
    }

    .episode-title {
        font-size: 14.5px;
        font-weight: 600;
        color: #F3F5F8;
    }

    .episode-meta {
        font-size: 12px;
        color: #9AA5B5;
        font-variant-numeric: tabular-nums;
    }

    .episode-summary {
        font-size: 13px;
        color: #B4BECB;
        line-height: 1.48;
    }

    /* Section Headings */
    .sec-head {
        margin-top: 1.8rem;
        margin-bottom: 0.85rem;
        padding-bottom: 0.45rem;
        border-bottom: 1px solid #262F3F;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: baseline;
        gap: 0.5rem;
    }

    .sec-title {
        font-size: 22px;
        font-weight: 600;
        color: #F3F5F8;
        letter-spacing: -0.015em;
    }

    .sec-sub {
        font-size: 13px;
        color: #8491A4;
    }

    /* Editorial Insight Rows (Investment Committee View — zero giant empty boxes) */
    .insight-list {
        border-top: 1px solid #262F3F;
        margin-top: 0.4rem;
        margin-bottom: 1.5rem;
    }

    .insight-row {
        display: grid;
        grid-template-columns: 44px minmax(0, 1.35fr) minmax(0, 1.1fr) minmax(0, 1.35fr);
        gap: 1.25rem;
        align-items: start;
        padding: 1.05rem 0.25rem;
        border-bottom: 1px solid #262F3F;
    }

    .insight-row:hover {
        background-color: rgba(28, 35, 48, 0.45);
    }

    .insight-num {
        font-size: 14px;
        font-weight: 600;
        color: #2EA89C;
        font-variant-numeric: tabular-nums;
        padding-top: 2px;
    }

    .insight-title {
        font-size: 15px;
        font-weight: 600;
        color: #F3F5F8;
        line-height: 1.35;
        margin-bottom: 0.35rem;
    }

    .insight-col-head {
        font-size: 11px;
        font-weight: 600;
        color: #8491A4;
        letter-spacing: 0.05em;
        margin-bottom: 0.25rem;
    }

    .insight-text {
        font-size: 13px;
        color: #B4BECB;
        line-height: 1.45;
    }

    .insight-stat {
        font-size: 13px;
        font-weight: 600;
        color: #F3F5F8;
        font-variant-numeric: tabular-nums;
        margin-bottom: 0.2rem;
    }

    /* Quiet inline notice */
    .quiet-note {
        border-left: 2px solid #D99B38;
        background-color: #161B24;
        padding: 0.65rem 0.95rem;
        font-size: 13px;
        color: #B4BECB;
        margin: 0.6rem 0 0.9rem 0;
        border-radius: 0 4px 4px 0;
    }

    .quiet-info {
        border-left: 2px solid #2EA89C;
        background-color: #161B24;
        padding: 0.65rem 0.95rem;
        font-size: 13px;
        color: #B4BECB;
        margin: 0.6rem 0 0.9rem 0;
        border-radius: 0 4px 4px 0;
    }

    /* Subtle chart containers */
    div[data-testid="stPlotlyChart"] {
        background-color: #161B24;
        border: 1px solid #262F3F;
        border-radius: 6px;
        padding: 0.35rem 0.45rem 0.2rem 0.45rem;
    }

    /* Widgets & Inputs */
    [data-testid="stWidgetLabel"] label,
    [data-testid="stWidgetLabel"] p {
        color: #B4BECB !important;
        font-size: 12px !important;
        font-weight: 500 !important;
    }

    [data-baseweb="input"],
    [data-baseweb="base-input"],
    [data-baseweb="select"] > div {
        background-color: #161B24 !important;
        color: #F3F5F8 !important;
        border-color: #262F3F !important;
        border-radius: 5px !important;
    }

    [data-baseweb="input"] input,
    [data-baseweb="select"] span,
    [data-baseweb="select"] input,
    [data-baseweb="select"] svg {
        color: #F3F5F8 !important;
        fill: #F3F5F8 !important;
        -webkit-text-fill-color: #F3F5F8 !important;
    }

    [data-baseweb="popover"], [data-baseweb="menu"], ul[role="listbox"] {
        background-color: #1C2330 !important;
        color: #F3F5F8 !important;
        border: 1px solid #334056 !important;
    }

    ul[role="listbox"] li, [role="option"] {
        background-color: #1C2330 !important;
        color: #F3F5F8 !important;
    }

    ul[role="listbox"] li:hover, [role="option"]:hover, [role="option"][aria-selected="true"] {
        background-color: #263144 !important;
        color: #FFFFFF !important;
    }

    .stButton > button {
        background-color: #1C2330 !important;
        color: #F3F5F8 !important;
        border: 1px solid #334056 !important;
        border-radius: 5px !important;
        font-size: 13px !important;
        font-weight: 500 !important;
    }

    .stButton > button:hover {
        border-color: #2EA89C !important;
        color: #FFFFFF !important;
    }

    /* Expanders (progressive disclosure) */
    [data-testid="stExpander"] {
        background-color: #161B24 !important;
        border: 1px solid #262F3F !important;
        border-radius: 6px !important;
        margin-top: 0.6rem !important;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary svg {
        background-color: #161B24 !important;
        color: #F3F5F8 !important;
        fill: #F3F5F8 !important;
        font-size: 13px !important;
        font-weight: 600 !important;
    }

    [data-testid="stExpanderDetails"] {
        background-color: #121720 !important;
        color: #B4BECB !important;
        border-top: 1px solid #262F3F;
    }

    /* Responsive: Tablet (<= 1024px) & Mobile (<= 640px) */
    @media (max-width: 1024px) {
        .kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .guide-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .chart-explain { grid-template-columns: 1fr; gap: 0.65rem; }
        .insight-row { grid-template-columns: 36px minmax(0, 1fr); gap: 0.6rem 1rem; }
        .insight-evidence, .insight-implication { grid-column: 2; }
    }

    @media (max-width: 640px) {
        .kpi-strip { grid-template-columns: 1fr; }
        .guide-grid { grid-template-columns: 1fr; }
        .block-container { padding-left: 1rem !important; padding-right: 1rem !important; }
        .exec-headline { font-size: 24px; }
        .insight-row { grid-template-columns: 1fr; }
        .insight-evidence, .insight-implication { grid-column: 1; }
    }
    </style>
    """
