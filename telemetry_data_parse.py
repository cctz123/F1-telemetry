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
    # pick_drivers is the newer, preferred API
    laps = session.laps.pick_drivers(driver_code)
    fastest_lap = laps.pick_fastest()
    tel = fastest_lap.get_telemetry()
    return fastest_lap, tel


def plot_speed_throttle_brake(tel, driver_code: str, session):
    plotting.setup_mpl()  # nicer style

    fig, ax1 = plt.subplots(figsize=(10, 6))

    # Speed vs distance
    ax1.plot(tel['Distance'], tel['Speed'], label='Speed [km/h]')
    ax1.set_xlabel('Distance along lap [m]')
    ax1.set_ylabel('Speed [km/h]')
    ax1.grid(True)

    # Throttle + brake on second axis
    ax2 = ax1.twinx()
    ax2.plot(tel['Distance'], tel['Throttle'], linestyle='--', label='Throttle [%]')
    ax2.plot(tel['Distance'], tel['Brake'] * 100, linestyle=':', label='Brake [%]')
    ax2.set_ylabel('Throttle / Brake [%]')

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right')

    title = f"{driver_code} - Fastest Lap ({session.event['EventName']} {session.event.year})"
    plt.title(title)
    plt.tight_layout()
    plt.show()


def parse_args():
    parser = argparse.ArgumentParser(
        description="F1 telemetry: single-driver fastest lap dashboard"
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
        help="Grand Prix name as FastF1 expects it, e.g. 'Bahrain', 'Las Vegas'"
    )
    parser.add_argument(
        "--session",
        type=str,
        default="R",
        help="Session code: R (race), Q (qualifying), FP1, FP2, FP3, SQ, SSR"
    )
    parser.add_argument(
        "--driver",
        type=str,
        default="VER",
        help="Driver code, e.g. VER, HAM, LEC"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    setup_cache()
    session = load_session(args.year, args.race, args.session)

    fastest_lap, tel = get_fastest_lap_telemetry(session, args.driver)
    print(f"Fastest lap time for {args.driver}: {fastest_lap['LapTime']}")
    print(tel.head())  # sanity check

    plot_speed_throttle_brake(tel, args.driver, session)


if __name__ == "__main__":
    main()
