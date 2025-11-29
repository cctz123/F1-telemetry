import os
import numpy as np
import pandas as pd
import streamlit as st
import fastf1
from fastf1 import plotting
import matplotlib.pyplot as plt

CACHE_DIR = "f1_cache"


# ---------- SETUP & DATA HELPERS ----------

def setup_cache():
    os.makedirs(CACHE_DIR, exist_ok=True)
    fastf1.Cache.enable_cache(CACHE_DIR)


def load_session(year: int, gp_name: str, session_code: str):
    session = fastf1.get_session(year, gp_name, session_code)
    session.load()
    return session


def get_fastest_lap_telemetry(session, driver_code: str):
    laps = session.laps.pick_drivers(driver_code)
    fastest_lap = laps.pick_fastest()
    tel = fastest_lap.get_telemetry()
    return fastest_lap, tel


def get_driver_label(session, driver_code: str):
    """
    Returns a friendly label like:
    '1 – VER (M. VERSTAPPEN)'
    """
    try:
        drv = session.get_driver(driver_code)
        number = drv.get("DriverNumber", "?")
        name = drv.get("BroadcastName", driver_code)
        return f"{number} – {driver_code} ({name})"
    except Exception:
        return driver_code


def format_timedelta(td):
    """Pretty-print a pandas Timedelta or similar; return '-' if missing."""
    if td is None or pd.isna(td):
        return "-"
    td_str = str(td)
    # Strip '0 days' if present
    if "days" in td_str:
        td_str = td_str.split("days")[-1].strip()
    # Trim microseconds for readability
    if "." in td_str:
        main, micro = td_str.split(".", 1)
        td_str = main + "." + micro[:3]  # keep ms
    return td_str


# ---------- PLOTTING FUNCTIONS ----------

def plot_speed_throttle_brake_fig(tel, driver_label: str, session):
    plotting.setup_mpl()

    fig, ax1 = plt.subplots(figsize=(10, 5))

    # Speed vs distance
    ax1.plot(tel["Distance"], tel["Speed"], label="Speed [km/h]")
    ax1.set_xlabel("Distance [m]")
    ax1.set_ylabel("Speed [km/h]")
    ax1.grid(True)

    # Throttle + brake on second axis
    ax2 = ax1.twinx()
    ax2.plot(tel["Distance"], tel["Throttle"], linestyle="--", label="Throttle [%]")
    ax2.plot(
        tel["Distance"],
        tel["Brake"] * 100,
        linestyle=":",
        label="Brake [%]",
    )
    ax2.set_ylabel("Throttle / Brake [%]")

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")

    title = (
        f"{driver_label} – Fastest Lap "
        f"({session.event['EventName']} {session.event.year})"
    )
    fig.suptitle(title)
    fig.tight_layout()
    return fig


def _rotate_points(xy: np.ndarray, angle: float) -> np.ndarray:
    """Rotate [x, y] coordinates by given angle (in radians) around origin."""
    rot_mat = np.array(
        [
            [np.cos(angle), np.sin(angle)],
            [-np.sin(angle), np.cos(angle)],
        ]
    )
    return np.matmul(xy, rot_mat)


def plot_track_map_with_sectors_fig(session, lap):
    """
    Draw the track map for this lap and color it by approximate sectors.

    - Uses lap.get_pos_data() to get X/Y around the track
    - Uses session.get_circuit_info().rotation to orient the map
    - Splits the lap into 3 equal chunks as 'sectors'
    """
    plotting.setup_mpl()

    pos = lap.get_pos_data()
    track_xy = pos.loc[:, ("X", "Y")].to_numpy()

    circuit_info = session.get_circuit_info()
    if circuit_info is not None:
        angle = circuit_info.rotation / 180.0 * np.pi
    else:
        angle = 0.0

    rotated = _rotate_points(track_xy, angle=angle)

    n = rotated.shape[0]
    if n < 3:
        sec1 = rotated
        sec2 = np.empty((0, 2))
        sec3 = np.empty((0, 2))
    else:
        idx1 = n // 3
        idx2 = 2 * n // 3
        sec1 = rotated[:idx1]
        sec2 = rotated[idx1:idx2]
        sec3 = rotated[idx2:]

    fig, ax = plt.subplots(figsize=(5, 5))

    if sec1.size > 0:
        ax.plot(sec1[:, 0], sec1[:, 1], label="Sector 1")
    if sec2.size > 0:
        ax.plot(sec2[:, 0], sec2[:, 1], label="Sector 2")
    if sec3.size > 0:
        ax.plot(sec3[:, 0], sec3[:, 1], label="Sector 3")

    ax.set_title(
        f"{session.event['EventName']} Track Map\n"
        "(Approximate sectors based on lap distance)"
    )
    ax.set_xticks([])
    ax.set_yticks([])
    ax.axis("equal")
    ax.legend(loc="upper right")
    fig.tight_layout()
    return fig


def plot_compare_speed_fig(session, driver1: str, driver2: str):
    plotting.setup_mpl()

    lap1, tel1 = get_fastest_lap_telemetry(session, driver1)
    lap2, tel2 = get_fastest_lap_telemetry(session, driver2)

    driver1_label = get_driver_label(session, driver1)
    driver2_label = get_driver_label(session, driver2)

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.plot(
        tel1["Distance"],
        tel1["Speed"],
        label=f"{driver1_label} Speed [km/h]",
    )
    ax.plot(
        tel2["Distance"],
        tel2["Speed"],
        label=f"{driver2_label} Speed [km/h]",
    )

    ax.set_xlabel("Distance [m]")
    ax.set_ylabel("Speed [km/h]")
    ax.set_title(
        f"Speed Comparison: {driver1_label} vs {driver2_label} "
        f"({session.event['EventName']} {session.event.year})"
    )
    ax.grid(True)
    ax.legend()
    fig.tight_layout()
    return fig, lap1, lap2, driver1_label, driver2_label


# ---------- STREAMLIT APP ----------

def main():
    st.set_page_config(page_title="F1 Telemetry Dashboard", layout="wide")

    setup_cache()

    st.title("🏎️ F1 Telemetry Dashboard (Historical Data)")

    st.markdown(
        """
This dashboard lets you explore **fastest lap telemetry and timing data** from Formula 1 sessions using FastF1.

- **Single Driver Telemetry** → speed, throttle, brake + lap & sector times.
- **Track Map & Sectors** → top-down circuit view split into three sectors.
- **Speed & Timing Comparison** → compare two drivers’ pace and sector breakdown.
        """
    )

    # Sidebar controls
    st.sidebar.header("Session Settings")

    year = st.sidebar.number_input(
        "Year", min_value=2018, max_value=2025, value=2025, step=1
    )
    gp_name = st.sidebar.text_input("Grand Prix Name", value="Las Vegas")
    session_code = st.sidebar.selectbox(
        "Session",
        options=["R", "Q", "FP1", "FP2", "FP3", "SQ", "SSR"],
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.header("Drivers")
    driver_single = st.sidebar.text_input(
        "Single Driver (for telemetry)", value="VER"
    )
    driver1 = st.sidebar.text_input("Compare: Driver 1", value="VER")
    driver2 = st.sidebar.text_input("Compare: Driver 2", value="LEC")

    if st.sidebar.button("Load Session"):
        with st.spinner("Loading session data..."):
            try:
                session = load_session(year, gp_name, session_code)
            except Exception as e:
                st.error(f"Failed to load session: {e}")
                return

        st.success(
            f"Loaded: {session.event['EventName']} {session.event.year} "
            f"- {session.session_info['Name']}"
        )

        # Layout: left = single driver + track map, right = comparison + timing table
        col1, col2 = st.columns([2, 2])

        # ---------- SINGLE DRIVER TELEMETRY + TRACK MAP + TIMING ----------
        with col1:
            st.subheader("Single Driver Telemetry & Timing")

            st.markdown(
                """
**Telemetry plot:**

- The **blue line** is the car’s **speed** over the lap distance.
- The **dashed line** shows **throttle** (how much the driver is on the gas).
- The **dotted line** shows **brake** (0–100%).

You can spot:
- Heavy braking zones (speed drop + brake spike),
- How quickly the driver returns to full throttle,
- Overall smoothness vs aggression across the lap.
                """
            )

            try:
                drv_code = driver_single.upper()
                fastest_lap, tel = get_fastest_lap_telemetry(session, drv_code)
                driver_label = get_driver_label(session, drv_code)

                lap_time = format_timedelta(fastest_lap["LapTime"])
                s1 = format_timedelta(fastest_lap.get("Sector1Time"))
                s2 = format_timedelta(fastest_lap.get("Sector2Time"))
                s3 = format_timedelta(fastest_lap.get("Sector3Time"))

                st.markdown(
                    f"""
**Driver:** {driver_label}  
**Fastest Lap Time:** `{lap_time}`  

**Sector Times:**
- S1: `{s1}`
- S2: `{s2}`
- S3: `{s3}`
                    """
                )

                fig_tel = plot_speed_throttle_brake_fig(tel, driver_label, session)
                st.pyplot(fig_tel)

                st.markdown("---")
                st.subheader("Track Map & Sectors")

                st.markdown(
                    """
This is the **top-down map** of that fastest lap:

- The line shows the car’s path around the circuit.
- Colors correspond to **Sector 1**, **Sector 2**, and **Sector 3** (split along the lap).
- It helps you connect “Sector 2 timing” to the actual physical part of the track.
                    """
                )

                fig_track = plot_track_map_with_sectors_fig(session, fastest_lap)
                st.pyplot(fig_track)

            except Exception as e:
                st.error(
                    f"Error loading telemetry/track map for {driver_single.upper()}: {e}"
                )

        # ---------- DRIVER COMPARISON + TIMING TABLE ----------
        with col2:
            st.subheader("Speed Comparison Between Two Drivers")

            st.markdown(
                """
**Comparison plot:**

- Each line is a driver’s **speed trace** over the same lap distance.
- Wherever one line is above the other, that driver is **faster at that point**.

Look for:
- Who **brakes later** into corners,
- Who carries more **mid-corner speed**,
- Who gets **back on throttle** earlier on exit.
                """
            )

            try:
                fig_compare, lap1, lap2, driver1_label, driver2_label = plot_compare_speed_fig(
                    session, driver1.upper(), driver2.upper()
                )
                st.pyplot(fig_compare)

                st.markdown("---")
                st.subheader("Timing Breakdown")

                # Build timing table
                lap1_time = lap1["LapTime"]
                lap2_time = lap2["LapTime"]
                lap_delta = lap2_time - lap1_time

                s1_1 = lap1.get("Sector1Time")
                s1_2 = lap2.get("Sector1Time")
                s2_1 = lap1.get("Sector2Time")
                s2_2 = lap2.get("Sector2Time")
                s3_1 = lap1.get("Sector3Time")
                s3_2 = lap2.get("Sector3Time")

                d_s1 = (s1_2 - s1_1) if (not pd.isna(s1_1) and not pd.isna(s1_2)) else None
                d_s2 = (s2_2 - s2_1) if (not pd.isna(s2_1) and not pd.isna(s2_2)) else None
                d_s3 = (s3_2 - s3_1) if (not pd.isna(s3_1) and not pd.isna(s3_2)) else None

                df = pd.DataFrame(
                    {
                        "Lap": [
                            format_timedelta(lap1_time),
                            format_timedelta(lap2_time),
                            format_timedelta(lap_delta),
                        ],
                        "Sector 1": [
                            format_timedelta(s1_1),
                            format_timedelta(s1_2),
                            format_timedelta(d_s1),
                        ],
                        "Sector 2": [
                            format_timedelta(s2_1),
                            format_timedelta(s2_2),
                            format_timedelta(d_s2),
                        ],
                        "Sector 3": [
                            format_timedelta(s3_1),
                            format_timedelta(s3_2),
                            format_timedelta(d_s3),
                        ],
                    },
                    index=[
                        driver1_label,
                        driver2_label,
                        "Δ (Driver 2 – Driver 1)",
                    ],
                )

                st.markdown(
                    """
This table shows **lap and sector times** for each driver, plus the **delta row**:

- Positive delta → Driver 2 is **slower** in that segment.
- Negative delta → Driver 2 is **faster** in that segment.

You can quickly say things like:
> “Driver 2 lost most of the time in Sector 2 but matched Sector 3.”
                    """
                )

                st.table(df)

            except Exception as e:
                st.error(
                    f"Error comparing {driver1.upper()} and {driver2.upper()}: {e}"
                )


if __name__ == "__main__":
    main()
