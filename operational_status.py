import streamlit as st

from report_store import (
    NETWORKS,
    DB_ERRORS,
    latest_reports,
    save_report,
    station_rows,
    status_source,
)


def show_status():
    st.header("Operational status")

    scope = st.radio(
        "Network", ["City to city", "Within Islamabad"], horizontal=True
    )
    network = "national" if scope == "City to city" else "islamabad"

    stations = {row[0]: row for row in station_rows(NETWORKS[network])}

    if not stations:
        st.info("This network has no stations yet.")
        return

    sid = st.selectbox(
        "Charging station",
        list(stations),
        key=f"report_station_{network}",
        format_func=lambda code: f"{code} · {stations[code][1].replace('_', ' ')}",
    )

    with st.form(f"report_{network}_{sid}"):
        choice = st.radio(
            "What did you observe?", ["Working", "Not working"], index=None
        )
        note = st.text_input("Optional note", max_chars=200)
        send = st.form_submit_button("Submit report", type="primary")

    if send:
        if choice is None:
            st.warning("Choose Working or Not working first.")
        else:
            status = "Available" if choice == "Working" else "Offline"

            try:
                save_report(network, sid, status, note)
            except DB_ERRORS as error:
                print("Station report save failed:", type(error).__name__, flush=True)
                print("Database error:", error, flush=True)
                st.error("Could not confirm the save. Refresh the status before retrying.")
            else:
                st.success(f"Report saved for {sid}.")

    st.button("Refresh status")
    reports = latest_reports(network)
    latest = (reports or {}).get(sid)

    effective = latest["status"] if latest else stations[sid][3]
    st.metric("Current operational status", effective)
    st.caption(status_source(reports, sid))

    if latest and latest["note"]:
        st.text(latest["note"])


st.html("""
<style>
.st-key-report_panel {
    background-color: #F1F5ED;
    color: #183B29;
    border-radius: 16px;
    padding: 24px;
}
</style>
""")

with st.container(key="report_panel"):
    show_status()