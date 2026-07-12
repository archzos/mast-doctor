"""Streamlit dashboard for per-run MAST failure-mode diagnosis."""

from __future__ import annotations

import argparse
from collections import Counter

import plotly.express as px
import streamlit as st

from mast_doctor.report.store import fetch_dashboard_payload


def render(db_path: str) -> None:
    """Render the latest run and its failure-mode distribution."""
    st.set_page_config(page_title="mast-doctor", layout="wide")
    st.title("mast-doctor dashboard")

    payload = fetch_dashboard_payload(db_path)
    run = payload["latest"]
    if run is None:
        st.info("No classified runs found. Execute `mast-doctor classify` first.")
        return

    labels = run["labels"]
    st.subheader(f"Run {run['run_id']} - {run['framework']}")
    st.caption(f"{run['trace_id']} · {run['taxonomy_version']}")

    counts = Counter(label["mode"] for label in labels if label["mode"])
    if counts:
        fig = px.bar(
            x=list(counts.keys()),
            y=list(counts.values()),
            labels={"x": "MAST mode", "y": "count"},
            title="Failure-mode breakdown",
        )
        st.plotly_chart(fig, use_container_width=True)

    columns = st.columns(3)
    with columns[0]:
        st.subheader("Framework aggregates")
        st.dataframe(payload["framework_counts"], use_container_width=True)
    with columns[1]:
        st.subheader("Category counts")
        st.dataframe(payload["category_counts"], use_container_width=True)
    with columns[2]:
        st.subheader("Confidence")
        if payload["confidence_values"]:
            conf_fig = px.histogram(x=payload["confidence_values"], nbins=10, title="Confidence distribution")
            st.plotly_chart(conf_fig, use_container_width=True)

    st.subheader("Cross-run rollups")
    st.dataframe(payload["run_rollups"], use_container_width=True)

    if payload["run_trends"]:
        trend_fig = px.line(
            payload["run_trends"],
            x="created_at",
            y="label_count",
            color="framework",
            markers=True,
            title="Label volume trend across runs",
        )
        st.plotly_chart(trend_fig, use_container_width=True)

    st.subheader("Evidence-backed labels")
    st.dataframe(labels, use_container_width=True)

    st.subheader("Evidence excerpts")
    excerpt_rows = [
        {
            "mode": label["mode"],
            "category": label["category"],
            "segment_index": label["segment_index"],
            "evidence_excerpt": label["evidence_excerpt"],
            "reasoning": label["reasoning"],
        }
        for label in labels
    ]
    st.dataframe(excerpt_rows, use_container_width=True)


def main() -> None:
    """CLI passthrough for direct dashboard execution."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="report/results.duckdb")
    args = parser.parse_args()
    render(args.db)


if __name__ == "__main__":
    main()
