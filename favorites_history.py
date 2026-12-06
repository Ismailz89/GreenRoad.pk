import json
from uuid import UUID
import streamlit as st
from profile_store import driver_code, profile_data, PROFILE_ERRORS
from report_store import NETWORKS

def show_page():
    st.header("Favorites & history")
    with st.expander("My driver code"):
        st.write("Keep this code to reopen your saved items after closing the browser.")
        st.code(driver_code())
        st.caption("Anyone with your code can open this demo profile.")

        with st.form("restore_driver_profile"):
            entered = st.text_input("Open an existing driver code", type="password")
            restore = st.form_submit_button("Open profile")

        if restore:
            try:
                code = str(UUID(entered.strip()))
                if profile_data(code) is None:
                    st.warning("No saved items were found for that code.")
                else:
                    st.session_state["gr_driver_code"] = code
                    st.rerun()
            except ValueError:
                st.warning("Paste the complete driver code.")
            except PROFILE_ERRORS:
                st.error("Could not open the saved profile.")

    code = driver_code()

    try:
        saved = profile_data(code) or ""
    except PROFILE_ERRORS:
        st.error("Could not load your favorites and history.")
        return

    favorites = []
    history = []

    for line in saved.splitlines():
        if line.startswith("F|"):
            favorites.append(line[2:])
        elif line.startswith("H|"):
            history.append(json.loads(line[2:]))

    favorite_tab, history_tab = st.tabs(["Favorite stations", "Recent activity"])

    with favorite_tab:
        network = st.radio(
            "Network",
            ["national", "islamabad"],
            format_func=lambda value: (
                "City to city" if value == "national" else "Within Islamabad"
            ),
            horizontal=True,
        )

        station_file = NETWORKS[network] / "stations.txt"
        try:
            stations = {}
            for line in station_file.read_text(encoding="utf-8-sig").splitlines():
                fields = line.split()
                if len(fields) >= 2 and not line.startswith("#"):
                    stations[fields[0]] = fields[1].replace("_", " ")
        except OSError:
            stations = {}
            st.warning("Could not load the station list for this network.")

        if stations:
            station_id = st.selectbox(
                "Choose a station",
                list(stations),
                format_func=lambda sid: f"{sid} · {stations[sid]}",
            )
            favorite = f"{network} / {station_id}"

            if st.button("Save favorite", disabled=favorite in favorites):
                try:
                    profile_data(code, "F|" + favorite)
                    st.rerun()
                except PROFILE_ERRORS:
                    st.error("Could not save this favorite.")

        st.subheader("My saved stations")
        if favorites:
            selected = st.selectbox("Saved stations", favorites)
            if st.button("Remove selected favorite"):
                try:
                    profile_data(code, "R|" + selected)
                    st.rerun()
                except PROFILE_ERRORS:
                    st.error("Could not remove this favorite.")
        else:
            st.info("Choose a station above to save your first favorite.")

    with history_tab:
        if not history:
            st.info("Search for a station or plan a route to see it here.")

        for item in reversed(history):
            with st.expander(f"{item['title']} · {item['time']}"):
                st.caption(f"Network: {item['network']} · Saved result")
                st.write("Original search")
                st.code(item["request"], language=None)
                st.write("Result at the time of the search")
                st.code(item["output"] or "No matching stations.", language=None)
st.html("""
<style>
.st-key-favorites_panel {
    background-color: #f1f5ed;
    color: #183b29;
    border-radius: 16px;
    padding: clamp(16px, 2vw, 28px);
}
</style>
""")

with st.container(key="favorites_panel"):
    show_page()