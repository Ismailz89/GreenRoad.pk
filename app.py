from pathlib import Path
import subprocess
import streamlit as st
from engine_build import ENGINE, prepare_engine
def home():
    import base64

    folder = Path(__file__).resolve().parent
    html = (folder / "home.html").read_text(encoding="utf-8")
    st.html("""
    <style>
    [class*="st-key-home_action_"] {
        box-sizing: border-box;
        padding-inline-start: clamp(0px, 16%, 30px);
    }

    [class*="st-key-home_action_"] button {
        background-color: #49752E;
        color: white;
        border: 0;
        border-radius: 999px;
        min-height: 44px;
        padding: 8px 22px;
    }

    [class*="st-key-home_action_"] button p {
        color: inherit;
        font-weight: 700;
    }

    [class*="st-key-home_action_"] button:hover {
        background-color: #355C20;
    }

    @media (max-width: 640px) {
        [class*="st-key-home_action_"] {
            padding-inline-start: 0;
        }
    }
    /* Align the five green homepage buttons on desktop */
    @media (min-width: 641px)
    {
        [class*="st-key-gr_open_"]
        {
            box-sizing: border-box;
            width: 100%;
            padding-inline-start: clamp(0px, 7vw, 145px);
        }
        /* Move the top two buttons left to line up with the row below */
        .st-key-gr_open_range,
        .st-key-gr_open_station
        {
            padding-inline-start: 0 !important;
        }
        [class*="st-key-gr_open_"] button
        {
            box-sizing: border-box;
            width: 250px !important;
            max-width: 100%;
            min-height: 44px;
            padding-inline: 12px !important;
            margin-inline: 0 !important;
        }
    }
    </style>
    """)
    # Support the forest photo if your HTML uses the embedded-image version.
    if "__ROAD_PHOTO__" in html:
        photo_file = folder / "static" / "forest-road.jpg"
        if not photo_file.is_file():
            st.error("Place forest-road.jpg inside the static folder.")
            return

        photo = base64.b64encode(photo_file.read_bytes()).decode("ascii")
        html = html.replace("__ROAD_PHOTO__", f"data:image/jpeg;base64,{photo}")

    st.html(html)

    features = [
        ("🔋", "Battery range",
         "Estimate how far your EV can travel using its current charge and energy consumption."),

        ("🔌", "Station finder",
         "Search by city or station ID and filter by connector, price, charging power, or status."),

        ("🛣️", "Route planner",
         "Compare the shortest qualifying route with the route that has the lowest estimated cost."),

        ("⚡", "Charging stops",
         "See where to recharge, how far each stop is, and whether your EV can reach it."),

        ("⚠️", "Operational status",
         "Report a faulty charger or a successful charge so the next driver sees the latest update."),

        ("⭐", "Favorites & history",
         "Save stations you use often and revisit your recent searches and routes."),
    ]

    st.html("""
    <style>
      h2.gr-features-heading {
        display: inline-block;
        margin: 0;
        padding: 10px 22px;
        border-radius: 12px;
        background-color: #173B2B;
        color: #B8C9AE;
        font-size: clamp(1.75rem, 2vw, 2rem);
        font-weight: 700;
        line-height: 1.2;
      }

      /* Nudge the calculator button right on larger screens. */
      @media (min-width: 1000px) {
        :is(.st-key-gr_open_range, .st-key-gr_open_station) button {
          transform: translateX(140px);  /* button position in features */
        }
      }
      @media (min-width: 641px) 
      {
        .st-key-gr_open_stops button 
        {
            margin-inline-start: clamp(0px, 4vw, 100px);
        }
    }
    </style>

    <h2 class="gr-features-heading">Project features</h2>
    """)

    # Each row has two cards, as in your reference image.
    for start in range(0, len(features), 2):
        columns = st.columns(2)

        for column, (icon, title, description) in zip(
            columns, features[start:start + 2]
        ):
            card_key = "gr_card_" + "_".join(title.lower().replace("&", "and").split())

            with column.container(key=card_key):
                icon_col, text_col = st.columns([1, 5], vertical_alignment="center")

                with icon_col:
                    st.html(f'<div class="gr-feature-icon" aria-hidden="true">{icon}</div>')

                with text_col:
                    st.html(f"""
                        <div class="gr-feature-copy">
                            <h3>{title}</h3>
                            <p>{description}</p>
                        </div>
                    """)

                    actions = {
                        "battery range": ("Open battery range calculator", "gr_open_range", range_page),
                        "station finder": ("Find a station", "gr_open_station", station_page),
                        "route planner": ("Plan a route", "gr_open_route", route_page),
                        "charging stops": ("View charging stops", "gr_open_stops", stops_page),
                        "operational status": ("Check or report status", "gr_open_status", status_page),
                        "favorites & history": ("Open favorites & history", "gr_open_favorites", favorites_page),
                    }

                    card_title = title.replace("&amp;", "&").strip().casefold()

                    if card_title in actions:
                        label, button_key, target_page = actions[card_title]

                        with st.container(key=f"home_action_{button_key}"):
                            if st.button(label, key=button_key, type="primary"):
                                st.switch_page(target_page)
def battery_range():
    st.html("""
    <style>
      .gr-battery-title {
        display: inline-block;
        margin: 0 0 12px;
        padding: 10px 18px;
        border-radius: 10px;
        background: #173B2B;
        color: #FFFFFF;
        font-size: clamp(1.8rem, 4vw, 2.6rem);
        line-height: 1.2;
      }

      [data-testid="stForm"] {
        background: #F1F5ED;
        border: 1px solid #A8BCA2;
        border-radius: 16px;
        padding: clamp(18px, 3vw, 32px);
      }

      [data-testid="stForm"] label,
      [data-testid="stForm"] label p {
        color: #183B29 !important;
        font-size: 20px !important;
        font-weight: 700;
        line-height: 1.4;
      }

      [data-testid="stForm"] input {
        background-color: #FFFFFF;
        color: #152C20;
        font-size: 18px;
      }
    </style>

    <h1 class="gr-battery-title">Check battery range</h1>
    """)
    with st.form("battery_form"):
        capacity = st.number_input("Battery capacity (kWh)", min_value=0.1, value=60.0)
        charge = st.number_input("Current charge (%)", min_value=0, max_value=100, value=50)
        usage = st.number_input("Consumption (kWh per 100 km)", min_value=0.1, value=20.0)
        calculate = st.form_submit_button("Calculate range")

    if calculate:
        if not ENGINE.is_file():
            st.error("Compile main.cpp first so ev_engine.exe exists.")
            return

        result = subprocess.run(
            [str(ENGINE), "range"],
            input=f"{capacity} {charge} {usage}\n",
            capture_output=True,
            text=True,
        )

        if result.returncode == 0:
            st.metric("Estimated remaining range", f"{result.stdout.strip()} km")
        else:
            st.error(result.stderr.strip())

st.set_page_config(
    page_title="GreenRoad.pk | EV Route Planner",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="auto",
)
st.html("""
<style>
  .stApp [data-testid="stMain"] {
    background-color: #dce5d8;
    background-image:
      linear-gradient(rgba(235, 242, 231, 0.24), rgba(235, 242, 231, 0.24)),
      url("app/static/forest-road.jpg");
    background-size: cover;
    background-position: center 48%;
    background-repeat: no-repeat;
    background-attachment: fixed;
  }

  .stApp [data-testid="stHeader"] {
    background: transparent;
  }

  /* Keep the title on its own dark-green panel. */
  .stApp .gr-hero {
    background: linear-gradient(180deg, #193727, #11291e);
  }
</style>
""")
home_page = st.Page(
    home,
    title="Home",
    icon="🏠",
    default=True,
)

range_page = st.Page(
    battery_range,
    title="Battery range",
    icon="🔋",
)
station_page = st.Page(
    "station_finder.py",
    title="Find a station",
    icon="🔌",
)
route_page = st.Page(
    "route_planner.py",
    title="Route planner",
    icon="🛣️",
    url_path="route_planner",
)
stops_page = st.Page(
    "charging_stops.py",
    title="Charging stops",
    icon="⚡",
    url_path="charging_stops",
)
status_page = st.Page(
    "operational_status.py",
    title="Operational status",
    icon="⚠️",
    url_path="operational_status",
)
favorites_page = st.Page(
    "favorites_history.py",
    title="Favorites & history",
    icon="⭐",
)
navigation = st.navigation(
    {"Index": [home_page, range_page, station_page, route_page, stops_page, status_page, favorites_page]},
    position="sidebar",
)
prepare_engine()
navigation.run()