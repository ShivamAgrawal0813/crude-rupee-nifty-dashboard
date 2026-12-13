"""AppShell entrypoint for Crude, Rupee & Nifty Investment Intelligence Dashboard."""

from __future__ import annotations

from pathlib import Path
import sys
import streamlit as st

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from dashboard.data_loader import load_dashboard_data
from dashboard.design_system import get_app_css, render_html
from dashboard.views.methodology import render_methodology_page
from dashboard.views.overview import render_overview_page
from dashboard.views.relationships import render_relationships_page
from dashboard.views.sensitivity import render_sensitivity_page
from dashboard.views.stress_tests import render_stress_tests_page

PAGES = ["Overview", "Relationships", "Sensitivity", "Stress Tests", "Methodology"]

st.set_page_config(
    page_title="Crude, Rupee & Nifty — Investment Risk Monitor",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def _render_top_shell(latest_snapshot_str: str) -> None:
    render_html(
        f"""
        <div class="shell-header">
            <div>
                <div class="shell-kicker">CRUDE × FX × INDIAN EQUITIES</div>
                <div class="shell-title">Investment Risk Monitor</div>
            </div>
            <div class="shell-meta-grid">
                <div class="shell-meta-item">
                    <span class="shell-meta-label">Study Period</span>
                    <span class="shell-meta-val">1 Apr 2016 – 31 Mar 2026</span>
                </div>
                <div class="shell-meta-item">
                    <span class="shell-meta-label">Latest Snapshot</span>
                    <span class="shell-meta-val">{latest_snapshot_str}</span>
                </div>
                <div class="shell-meta-item">
                    <span class="shell-meta-label">Data Status</span>
                    <span class="shell-meta-val" style="color:#2EA89C;">Validated / Latest Available</span>
                </div>
            </div>
        </div>
        """
    )


def main() -> None:
    st.markdown(get_app_css(), unsafe_allow_html=True)
    data = load_dashboard_data()
    latest_dt = data["compiled"]["date"].max().strftime("%d %b %Y")

    _render_top_shell(latest_dt)

    active_page = st.segmented_control(
        "Workspace Navigation",
        options=PAGES,
        default="Overview",
        selection_mode="single",
        label_visibility="collapsed",
        key="nav_page",
    )
    if active_page is None:
        active_page = "Overview"

    if active_page == "Overview":
        render_overview_page(data)
    elif active_page == "Relationships":
        render_relationships_page(data)
    elif active_page == "Sensitivity":
        render_sensitivity_page(data)
    elif active_page == "Stress Tests":
        render_stress_tests_page(data)
    elif active_page == "Methodology":
        render_methodology_page()


if __name__ == "__main__":
    main()
