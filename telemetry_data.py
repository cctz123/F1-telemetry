import os
import fastf1
from fastf1 import plotting
import matplotlib.pyplot as plt

# ---------- CONFIG ----------
YEAR = 2025
GP_NAME = "Las Vegas"   # this is what FastF1 is already loading for you
SESSION_CODE = "R"      # R = Race, Q = Quali, FP1/FP2/FP3 also possible
DRIVER_CODE = "VER"     # change to 'HAM', 'LEC', etc.
CACHE_DIR = "f1_cache"
# ----------------------------

def setup_cache():
    os.makedirs(CACHE_DIR, exist_ok=True)
    fastf1.Cache.enable_cache(CACHE_DIR)

def load_session(year: int, gp_name: str, session_code: str):
    session = fastf1.get_session(year, gp_name, session_code)
    session.load()
    return session

def get_fastest_lap_telemetry(session, driver_code: str):
    # new API: pick_drivers instead of pick_driver
    laps = session.laps.pick_drivers(driver_code)
    fastest_lap = laps.pick_fastest()
    tel = fastest_lap.get_telemetry()
    return fastest_lap, tel

def plot_speed_throttle_brake(tel, driver_code: str, session):
    plotting.setup_mpl()  # nicer default style

    fig, ax1 = plt.subplots(figsize=(10, 6))

    # Speed trace
    ax1.plot(tel['Distance'], tel['Speed'], label='Speed [km/h]')
    ax1.set_xlabel('Distance along lap [m]')
    ax1.set_ylabel('Speed [km/h]')
    ax1.grid(True)

    # Second y-axis for throttle/brake
    ax2 = ax1.twinx()
    ax2.plot(tel['Distance'], tel['Throttle'], linestyle='--', label='Throttle [%]')
    # brake is often 0/1, scale to 0–100 for display
    ax2.plot(tel['Distance'], tel['Brake'] * 100, linestyle=':', label='Brake [%]')
    ax2.set_ylabel('Throttle / Brake [%]')

    # Build combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right')

    title = f"{driver_code} - Fastest Lap ({session.event['EventName']} {session.event.year})"
    plt.title(title)
    plt.tight_layout()
    plt.show()

def main():
    setup_cache()
    session = load_session(YEAR, GP_NAME, SESSION_CODE)

    fastest_lap, tel = get_fastest_lap_telemetry(session, DRIVER_CODE)
    print(f"Fastest lap time for {DRIVER_CODE}: {fastest_lap['LapTime']}")
    print(tel.head())  # sanity check

    plot_speed_throttle_brake(tel, DRIVER_CODE, session)

if __name__ == "__main__":
    main()
