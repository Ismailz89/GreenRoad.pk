from pathlib import Path
import os
import subprocess
from report_store import run_with_reports, status_source #operational status link
import streamlit as st
from profile_store import remember_activity

folder = Path(__file__).resolve().parent
engine = folder / ("ev_engine.exe" if os.name == "nt" else "ev_engine")


def display_name(name):
    return name.replace("_", " ")


def clear_endpoints():
    st.session_state.pop("gr_last_trip", None)
    st.session_state.rp_from = None
    st.session_state.rp_to = None


def clear_route():
    clear_endpoints()

    for key in ("rp_capacity", "rp_charge", "rp_use", "rp_price", "rp_plug"):
        st.session_state[key] = None

    st.session_state.rp_pref = "Shortest distance"


def show_route():
    st.header("Plan an EV route")

    scope = st.radio(
        "Route type",
        ["City to city", "Within city"],
        horizontal=True,
        key="rp_scope",
        on_change=clear_endpoints,
    )

    if scope == "Within city":
        data_folder = folder / "data" / "islamabad"
        st.caption(
            "Islamabad demo. Road distances, charger details and "
            "availability are simulated."
        )
    else:
        data_folder = folder
        st.caption("Road distances and station data are from the proposed project dataset.")

    # Build the dropdowns from the selected network.
    try:
        places = set()
        road_file = data_folder / "roads.txt"

        for line in road_file.read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                start, end, _, _ = line.split()
                places.update((start, end))

        if not places:
            raise ValueError("The road file is empty.")

    except (OSError, ValueError) as error:
        st.error(f"Check {data_folder / 'roads.txt'}. {error}")
        return

    places = sorted(places)

    # Set initial values only when the page first creates these fields.
    defaults = {
        "rp_from": "Islamabad" if "Islamabad" in places else None,
        "rp_to": "Lahore" if "Lahore" in places else None,
        "rp_capacity": 40.0,
        "rp_charge": 100,
        "rp_use": 20.0,
        "rp_price": 50.0,
        "rp_plug": "CCS2",
        "rp_pref": "Shortest distance",
    }

    for key, value in defaults.items():
        st.session_state.setdefault(key, value)

    with st.form("plan_ev_route"):
        left, right = st.columns(2)

        with left:
            origin = st.selectbox(
                "Starting location", places,
                index=None, format_func=display_name, key="rp_from",
            )
            capacity = st.number_input(
                "Battery capacity (kWh)",
                min_value=0.1, value=None, key="rp_capacity",
            )
            consumption = st.number_input(
                "Consumption (kWh per 100 km)",
                min_value=0.1, value=None, key="rp_use",
            )
            connector = st.selectbox(
                "Vehicle connector", ["CCS2", "Type2", "GBT_DC"],
                index=None, key="rp_plug",
            )

        with right:
            destination = st.selectbox(
                "Destination", places,
                index=None, format_func=display_name, key="rp_to",
            )
            percent = st.number_input(
                "Current charge (%)",
                min_value=0, max_value=100, value=None, key="rp_charge",
            )
            tariff = st.number_input(
                "Starting energy price (PKR/kWh)",
                min_value=0.0, value=None, key="rp_price",
            )
            preference = st.radio(
                "Optimize for", ["Shortest distance", "Lowest estimated cost"],
                index=None, key="rp_pref",
            )

        with st.container(horizontal=True, horizontal_alignment="distribute"):
            submitted = st.form_submit_button("Plan route", type="primary")
            st.form_submit_button("Clear", type="primary", on_click=clear_route)

    if not submitted:
        return
    st.session_state.pop("gr_last_trip", None)

    if None in (origin, destination, capacity, percent, consumption,
                tariff, connector, preference):
        st.warning("Choose both locations and complete the EV details before planning.")
        return
    
    mode = "distance" if preference == "Shortest distance" else "cost"
    request = f"{origin} {destination} {connector} {capacity} {percent} {consumption} {mode} {tariff}\n"
    try:
        result, reports = run_with_reports(
            engine, "route-web", request, data_folder
        )
    except FileNotFoundError:
        st.error("Compile the C++ engine in the project folder first.")
        return
    except subprocess.CalledProcessError as error:
        st.error(error.stderr.strip() or "The C++ route command failed. Rebuild the engine.")
        return
    except (OSError, subprocess.TimeoutExpired) as error:
        st.error(f"Could not run the route planner. {error}")
        return

    lines = result.stdout.splitlines()
    if lines == ["NONE"] or (lines and lines[0].startswith("OK\t")):
        remember_activity(
            f"Route · {origin.replace('_', ' ')} → {destination.replace('_', ' ')}",
            data_folder.name if data_folder.name == "islamabad" else "national",
            request,
            result.stdout,
        )
    if lines == ["NONE"] or (lines and lines[0].startswith("OK\t")):
        st.session_state["gr_last_trip"] = {
            "origin": display_name(origin),
            "destination": display_name(destination),
            "scope": scope,
            "connector": connector,
            "reports": reports,
            "preference": preference,
            "legs": None if lines == ["NONE"] else [
                line.split("\t") for line in lines[1:]
            ],
        }
    if lines == ["NONE"]:
        st.info("No qualifying route was found.")
        return
    if not lines or not lines[0].startswith("OK\t"):
        st.error("The engine returned an unexpected result. Check the route-web command in main.cpp.")
        return

    _, total_km, total_cost = lines[0].split("\t")
    distance_box, cost_box = st.columns(2)
    distance_box.metric("Total road distance", f"{total_km} km")
    cost_box.metric("Estimated energy cost", f"PKR {float(total_cost):,.2f}")
    if origin == destination:
        st.info("You are already at the destination.")
        return

    rows = []
    for line in lines[1:]:
        track, km, arrival, cost = line.split("\t")
        rows.append({
            "Roads in travel order": display_name(track),
            "Leg (km)": int(km),
            "On arrival": arrival,
            "Status update": 
            (
                status_source(reports, arrival.split()[0])
                if arrival != "Destination" else "—"
            ),
            "Estimated PKR": float(cost),
        })
    st.dataframe(rows, hide_index=True)
    st.caption(
        "The first leg uses your current charge. After each recommended stop the EV can use its "
        "full range. Each leg is limited to 200 km. The cost estimate prices energy used on each "
        "leg at its departure tariff."
    )


st.html("""
<style>
.st-key-route_panel {
    background: #f1f5ed;
    color: #183b29;
    border-radius: 16px;
    padding: 24px;
}
</style>
""")
with st.container(key="route_panel"):
    show_route()
