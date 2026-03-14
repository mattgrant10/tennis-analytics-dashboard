from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tennis_analytics.pipeline import load_dashboard_payload
from tennis_analytics.utils.config import load_all_configs


def main() -> None:
    configs = load_all_configs(REPO_ROOT)
    payload = load_dashboard_payload(REPO_ROOT)

    st.set_page_config(page_title="Tennis Analytics Dashboard", layout="wide")
    st.title(configs["app"]["dashboard"]["title"])
    st.caption("Scaffold dashboard using mock data through the ingestion -> processing -> analytics -> model pipeline.")

    matches = payload["matches"]
    if not matches:
        st.warning("No matches available.")
        return

    labels = [entry["scorecard"]["title"] for entry in matches]
    selected_label = st.sidebar.selectbox("Select live match", options=labels)
    selected = matches[labels.index(selected_label)]

    scorecard = selected["scorecard"]
    context = selected["live_context"]
    service_return = selected["service_return"]
    pressure = selected["pressure"]
    momentum = selected["momentum"]
    momentum_series = selected["momentum_series"]
    win_probability = selected["win_probability"]

    top_left, top_right = st.columns([2, 1])
    with top_left:
        st.subheader(scorecard["title"])
        st.write(scorecard["subtitle"])
        st.metric("Score", scorecard["score"])
        st.write({"game_score": scorecard["game_score"], "status": scorecard["status"], "surface": scorecard["surface"]})
    with top_right:
        if win_probability["available"]:
            st.metric("Player A Win Probability", f"{win_probability['value']:.1%}")
        else:
            st.info(win_probability["detail"])

    tabs = st.tabs(["Live Context", "Service & Return", "Pressure", "Momentum", "Debug"])
    with tabs[0]:
        st.json(context)
    with tabs[1]:
        st.dataframe(pd.DataFrame(service_return).T)
    with tabs[2]:
        st.json(pressure)
    with tabs[3]:
        chart_df = pd.DataFrame({"sequence": momentum_series["x"], "state": momentum_series["y"]})
        st.line_chart(chart_df.set_index("sequence"))
        st.json(momentum)
    with tabs[4]:
        st.json(selected)


if __name__ == "__main__":
    main()
