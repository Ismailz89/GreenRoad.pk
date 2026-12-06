from datetime import timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess

import psycopg
import streamlit as st


ROOT = Path(__file__).resolve().parent

NETWORKS = {
    "national": ROOT,
    "islamabad": ROOT / "data" / "islamabad",
}

PKT = timezone(timedelta(hours=5))
DB_ERRORS = (psycopg.Error, FileNotFoundError, KeyError)


def station_rows(folder):
    lines = (folder / "stations.txt").read_text(
        encoding="utf-8-sig"
    ).splitlines()

    return [line.split() for line in lines if line.strip()]


def connect():
    return psycopg.connect(
        st.secrets["GREENROAD_DB_URL"],
        connect_timeout=5,
    )


def save_report(network, station_id, status, note):
    with connect() as db:
        db.execute(
            """
            insert into greenroad.station_reports
                (network, station_id, status, note)
            values (%s, %s, %s, %s)
            """,
            (network, station_id, status, note.strip()),
        )


def latest_reports(network):
    try:
        with connect() as db:
            rows = db.execute(
                """
                select distinct on (station_id)
                    station_id, status, reported_at, note
                from greenroad.station_reports
                where network = %s
                order by station_id, reported_at desc, report_id desc
                """,
                (network,),
            ).fetchall()

    except DB_ERRORS:
        st.warning("Driver reports are unavailable. Showing simulated dataset status.")
        return None

    return {
        sid: {
            "status": status,
            "time": at.astimezone(PKT).strftime("%d %b %Y, %H:%M PKT"),
            "note": note,
        }
        for sid, status, at, note in rows
    }


def status_source(reports, sid):
    if reports is None:
        return "Dataset only · driver reports unavailable"

    if sid not in reports:
        return "Dataset status · no driver reports"

    item = reports[sid]
    label = "working" if item["status"] == "Available" else "not working"
    return f"Driver reported {label} · {item['time']}"


def run_with_reports(engine, command, request, data_folder):
    folder = Path(data_folder).resolve()
    network = next(name for name, path in NETWORKS.items() if path == folder)
    reports = latest_reports(network)

    def run(working_folder):
        return subprocess.run(
            [str(Path(engine).resolve()), command],
            input=request,
            cwd=working_folder,
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )

    if not reports:
        return run(folder), reports

    rows = station_rows(folder)
    offline = {}

    for row in rows:
        sid, town = row[:2]

        if sid in reports:
            if row[3] == "Available" and reports[sid]["status"] == "Offline":
                offline[sid] = town.replace("_", " ")

            row[3] = reports[sid]["status"]

    with TemporaryDirectory() as directory:
        snapshot = Path(directory)
        shutil.copyfile(folder / "roads.txt", snapshot / "roads.txt")

        (snapshot / "stations.txt").write_text(
            "".join(" ".join(row) + "\n" for row in rows),
            encoding="utf-8",
        )

        result = run(snapshot)

    # Tell the driver when an outage changed a previously recommended stop.
    if command == "route-web" and offline:
        for line in run(folder).stdout.splitlines()[1:]:
            arrival = line.split("\t")[2]
            sid = arrival.split()[0]

            if sid in offline:
                st.warning(
                    f"Skipped {sid} at {offline[sid]}. "
                    f"{status_source(reports, sid)}."
                )

    return result, reports