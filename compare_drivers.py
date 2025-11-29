import os
import fastf1
from fastf1 import plotting
import matplotlib.pyplot as plt

CACHE_DIR = "f1_cache"

YEAR = 2025
GP_NAME = "Las Vegas"
SESSION_CODE = "R"
DRIVER_1 = "VER"
DRIVER_2 = "LEC"   # pick another driver code from the list printed in your logs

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

def compare_speed(session, driver1: str, driver2: str):
    plotting.setup_mpl()

    lap1, tel1 = get_fastest_lap_telemetry(session, driver1)
    lap2, tel2 = get_fastest_lap_telemetry(session, driver2)

    print(f"{driver1} fastest lap: {lap1['LapTime']}")
    print(f"{driver2} fastest lap: {lap2['LapTime']}")

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(tel1['Distance'], tel1['Speed'], label=f'{driver1} Speed [km/h]')
    ax.plot(tel2['Distance'], tel2['Speed'], label=f'{driver2} Speed [km/h]')

    ax.set_xlabel('Distance along lap [m]')
    ax.set_ylabel('Speed [km/h]')
    ax.set_title(f'Speed Comparison: {driver1} vs {driver2} ({session.event["EventName"]} {session.event.year})')
    ax.grid(True)
    ax.legend()

    plt.tight_layout()
    plt.show()

def main():
    setup_cache()
    session = load_session(YEAR, GP_NAME, SESSION_CODE)
    compare_speed(session, DRIVER_1, DRIVER_2)

if __name__ == "__main__":
    main()
