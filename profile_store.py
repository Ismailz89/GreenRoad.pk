import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import streamlit as st
from psycopg.rows import tuple_row
from report_store import connect, DB_ERRORS

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / ("ev_engine.exe" if os.name == "nt" else "ev_engine")
PROFILE_ERRORS = DB_ERRORS + (OSError, subprocess.SubprocessError)

def driver_code():
    if "gr_driver_code" not in st.session_state:
        st.session_state["gr_driver_code"] = str(uuid4())
    return st.session_state["gr_driver_code"]

def profile_data(code, change=None):
    with connect() as db, db.transaction(), db.cursor(row_factory=tuple_row) as cur:
        cur.execute(
            "SELECT set_config('greenroad.profile_id', %s, true)",
            (code,),
        )

        if change is None:
            cur.execute(
                "SELECT saved_items FROM greenroad.driver_profiles WHERE profile_id = %s",
                (code,),
            )
            row = cur.fetchone()
            return row[0] if row else None

        cur.execute(
            """INSERT INTO greenroad.driver_profiles (profile_id)
               VALUES (%s) ON CONFLICT (profile_id) DO NOTHING""",
            (code,),
        )
        cur.execute(
            """SELECT saved_items FROM greenroad.driver_profiles
               WHERE profile_id = %s FOR UPDATE""",
            (code,),
        )
        saved = cur.fetchone()[0]

        result = subprocess.run(
            [str(ENGINE), "profile"],
            input=saved + change + "\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
            timeout=10,
            cwd=ROOT,
        )

        cur.execute(
            "UPDATE greenroad.driver_profiles SET saved_items = %s WHERE profile_id = %s",
            (result.stdout, code),
        )
        return result.stdout

def remember_activity(title, network, request, output):
    entry = {
        "title": title,
        "network": network,
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "request": request.strip(),
        "output": output.strip(),
    }
    try:
        profile_data(driver_code(), "H|" + json.dumps(entry))
    except PROFILE_ERRORS:
        st.warning("Your result is available, but it could not be saved to history.")