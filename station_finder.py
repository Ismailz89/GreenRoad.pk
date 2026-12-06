from pathlib import Path
import os
import subprocess
from report_store import NETWORKS, run_with_reports, status_source #operationality status link
import streamlit as st
from profile_store import remember_activity

def clear_station_search():
    st.session_state["sf_query"] = ""
    st.session_state["sf_connector"] = "All"
    st.session_state["sf_status"] = "All"
    st.session_state["sf_min_power"] = 0
    st.session_state["sf_max_price"] = None
    
folder = Path(__file__).resolve().parent
engine = folder / ("ev_engine.exe" if os.name == "nt" else "ev_engine")

st.html("""
<style>
.st-key-station_panel {
    background: #F1F5ED;
    color: #183B29;
    border-radius: 16px;
    padding: 24px;
}
</style>
""")

with st.container(key="station_panel"):
    st.header("Find a charging station")
    st.caption("Prices and availability are from the proposed project dataset.")

    search_scope = st.radio(
        "Search network", ["City to city", "Within Islamabad"],
        horizontal=True, key="sf_network",
    )
    search_network = "national" if search_scope == "City to city" else "islamabad"

    with st.form("station_search"):
        query = st.text_input(
            "Station ID or city",
            placeholder="EV001 or Rahim Yar Khan",
            key="sf_query",
        )

        left, right = st.columns(2)

        with left:
            connector = st.selectbox(
                "Connector",
                ["All", "CCS2", "Type2", "GBT_DC"],
                key="sf_connector",
            )
            min_power = st.number_input(
                "Minimum power (kW)",
                min_value=0,
                key="sf_min_power",
            )

        with right:
            status = st.selectbox(
                "Station status",
                ["All", "Available", "Offline"],
                key="sf_status",
            )
            max_price = st.number_input(
                "Maximum price (PKR/kWh)",
                min_value=0.0,
                value=None,
                key="sf_max_price",
            )

        with st.container(horizontal=True, horizontal_alignment="distribute"):
            submitted = st.form_submit_button("Search stations", type="primary")
            st.form_submit_button("Clear", type="primary", on_click=clear_station_search)
    if submitted:
        limit = -1 if max_price is None else max_price
        request = f"{query.strip()}\n{connector} {status} {min_power} {limit}\n"

        try:
            result, reports = run_with_reports(
                engine, "stations", request, NETWORKS[search_network]
            )
            if result.returncode == 0:
                query_label = st.session_state.get("sf_query") or "All stations"
                remember_activity(
                    f"Station search · {query_label}",
                    search_network,
                    request,
                    result.stdout,
                )
        except subprocess.CalledProcessError as error:
            st.error(error.stderr.strip() or "The station search failed.")
            st.stop()
        except (OSError, subprocess.TimeoutExpired) as error:
            st.error(f"Could not run the C++ engine: {error}")
            st.stop()

        rows = []
        for line in result.stdout.splitlines():
            code, city, plug, state, power, price = line.split("\t")
            rows.append({
                "Station ID": code,
                "City": city.replace("_", " "),
                "Connector": plug,
                "Status": state,
                "Status source": status_source(reports, code),
                "Power (kW)": float(power),
                "Price (PKR/kWh)": float(price),
            })

        if rows:
            st.write(f"Matching stations: {len(rows)}")
            st.dataframe(rows, hide_index=True)
        else:
            st.info("No matching stations. Try another city or loosen a filter.")