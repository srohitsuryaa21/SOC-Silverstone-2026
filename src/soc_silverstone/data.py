from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd


def enable_fastf1_cache(cache_dir: Path) -> None:
    import fastf1

    cache_dir.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(cache_dir))


def load_session(year: int, event: str, session_code: str, cache_dir: Path):
    import fastf1

    enable_fastf1_cache(cache_dir)
    session = fastf1.get_session(year, event, session_code)
    resolved_event_name = str(session.event.get("EventName", ""))
    if resolved_event_name.casefold() != event.casefold():
        raise ValueError(
            f"FastF1 resolved event '{event}' to '{resolved_event_name}'. "
            "Use the exact EventName from fastf1.get_event_schedule()."
        )
    session.load(telemetry=True, weather=True, messages=True)
    return session


def teammate_pairs(session) -> dict[str, list[str]]:
    """Return team -> driver abbreviation pairs from the session results."""
    results = session.results.copy()
    if results.empty:
        laps = session.laps[["Driver", "Team"]].dropna().drop_duplicates()
        grouped = laps.groupby("Team")["Driver"].apply(lambda s: sorted(set(s)))
        return {team: drivers for team, drivers in grouped.items() if len(drivers) >= 2}

    driver_col = "Abbreviation" if "Abbreviation" in results.columns else "Driver"
    team_col = "TeamName" if "TeamName" in results.columns else "Team"
    pairs: dict[str, list[str]] = {}
    for team, group in results.dropna(subset=[driver_col, team_col]).groupby(team_col):
        drivers = sorted(group[driver_col].astype(str).unique().tolist())
        if len(drivers) >= 2:
            pairs[str(team)] = drivers[:2]
    return pairs


def valid_driver_laps(session, driver: str) -> pd.DataFrame:
    if hasattr(session.laps, "pick_drivers"):
        laps = session.laps.pick_drivers(driver).copy()
    else:
        laps = session.laps.pick_driver(driver).copy()
    if hasattr(laps, "pick_accurate"):
        laps = laps.pick_accurate()
    if "Deleted" in laps.columns:
        laps = laps[laps["Deleted"] != True]  # noqa: E712
    return laps


def lap_telemetry(lap) -> pd.DataFrame:
    tel = lap.get_telemetry().copy()
    if "Distance" not in tel.columns and hasattr(tel, "add_distance"):
        tel = tel.add_distance()
    keep = [
        col
        for col in ["Date", "SessionTime", "Time", "Distance", "Speed", "Throttle", "Brake", "RPM", "nGear", "X", "Y"]
        if col in tel.columns
    ]
    tel = tel[keep].dropna(subset=["Distance", "Speed", "Throttle"])
    tel["LapNumber"] = int(lap["LapNumber"])
    tel["Driver"] = str(lap["Driver"])
    return tel


def iter_lap_telemetry(session, drivers: Iterable[str]):
    for driver in drivers:
        for _, lap in valid_driver_laps(session, driver).iterlaps():
            try:
                tel = lap_telemetry(lap)
            except Exception as exc:  # FastF1 can fail on sparse or missing laps.
                print(f"Skipping {session.name} {driver} lap {lap['LapNumber']}: {exc}")
                continue
            if not tel.empty:
                yield driver, int(lap["LapNumber"]), tel


def weather_frame(session) -> pd.DataFrame:
    weather = getattr(session, "weather_data", pd.DataFrame()).copy()
    return pd.DataFrame(weather)
