import streamlit as st
from report_store import status_source # operationality status link

def show_stops():
    st.header("Charging stops")
    trip = st.session_state.get("gr_last_trip")

    if trip is None:
        st.info("Plan a route to see its charging stops here.")
        return

    st.subheader(f"{trip['origin']} → {trip['destination']}")
    st.caption(f"{trip['scope']} · {trip['connector']} · {trip['preference']}")

    legs = trip["legs"]

    if legs is None:
        st.warning("No qualifying route was found for this trip.")
        return

    if not legs:
        st.info("You are already at the destination.")
        return

    itinerary = []
    distance_so_far = 0

    for track, km, arrival, _ in legs:
        distance_so_far += int(km)

        # The last town in each C++ road track is where this leg ends.
        location = track.rsplit("--> ", 1)[-1].replace("_", " ")

        itinerary.append({
            "Location": location,
            "On arrival": arrival,
            "Status when planned": 
            (
                status_source(trip.get("reports"), arrival.split()[0])
                if arrival != "Destination" else "—"
            ),
            "Leg distance (km)": int(km),
            "Distance from start (km)": distance_so_far,
        })

    # The final row is the destination. Earlier rows are charging stops.
    if len(itinerary) == 1:
        st.success(
            f"No charging stop needed. The destination is {distance_so_far} km away."
        )
    else:
        first = itinerary[0]
        st.success(
            f"First charging stop: {first['Location']} — {first['On arrival']}, "
            f"{first['Leg distance (km)']} km from your starting point."
        )

    st.dataframe(itinerary, hide_index=True)


st.html("""
<style>
.st-key-stops_panel {
    background-color: #F1F5ED;
    color: #183B29;
    border-radius: 16px;
    padding: 24px;
}
</style>
""")

with st.container(key="stops_panel"):
    show_stops()
    st.page_link("route_planner.py", label="Open route planner", icon="🛣️")