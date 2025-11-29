import os
import argparse
import fastf1
from fastf1 import plotting
import matplotlib.pyplot as plt

CACHE_DIR = "f1_cache"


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
    ax.set_title(
        f'Speed Comparison: {driver1} vs {driver2} '
        f'({session.event["EventName"]} {session.event.year})'
    )
    ax.grid(True)
    ax.legend()

    plt.tight_layout()
    plt.show()


def parse_args():
    parser = argparse.ArgumentParser(
        description="F1 telemetry: compare fastest laps of two drivers"
    )
    parser.add_argument(
        "--year",
        type=int,
        default=2025,
        help="Season year, e.g. 2025"
    )
    parser.add_argument(
        "--race",
        type=str,
        default="Las Vegas",
        help="Grand Prix name as FastF1 expects it"
    )
    parser.add_argument(
        "--session",
        type=str,
        default="R",
        help="Session code: R, Q, FP1, FP2, FP3, SQ, SSR"
    )
    parser.add_argument(
        "--driver1",
        type=str,
        default="VER",
        help="First driver code, e.g. VER"
    )
    parser.add_argument(
        "--driver2",
        type=str,
        default="LEC",
        help="Second driver code, e.g. LEC"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    setup_cache()
    session = load_session(args.year, args.race, args.session)
    compare_speed(session, args.driver1, args.driver2)


if __name__ == "__main__":
    main()
