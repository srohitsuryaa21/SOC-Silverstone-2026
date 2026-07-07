from __future__ import annotations

import numpy as np
import pandas as pd

from .config import TyreConfig


def _lap_seconds(series: pd.Series) -> pd.Series:
    if np.issubdtype(series.dtype, np.timedelta64):
        return series.dt.total_seconds()
    return pd.to_timedelta(series).dt.total_seconds()


def stint_table(session, team_by_driver: dict[str, str], config: TyreConfig) -> pd.DataFrame:
    laps = session.laps.copy()
    keep = [
        col
        for col in [
            "Driver",
            "LapNumber",
            "LapTime",
            "Stint",
            "Compound",
            "TyreLife",
            "PitInTime",
            "PitOutTime",
            "Deleted",
        ]
        if col in laps.columns
    ]
    laps = laps[keep].copy()
    laps = laps.dropna(subset=["Driver", "LapTime", "Stint", "TyreLife"])
    if config.exclude_pit_in_out:
        if "PitInTime" in laps.columns:
            laps = laps[laps["PitInTime"].isna()]
        if "PitOutTime" in laps.columns:
            laps = laps[laps["PitOutTime"].isna()]
    if "Deleted" in laps.columns:
        laps = laps[laps["Deleted"] != True]  # noqa: E712

    laps = laps.copy()
    laps["LapTimeSeconds"] = _lap_seconds(laps["LapTime"])
    laps["Team"] = laps["Driver"].map(team_by_driver)
    return laps


def degradation_slopes(stint_laps: pd.DataFrame, config: TyreConfig) -> pd.DataFrame:
    rows = []
    group_cols = ["Session", "Team", "Driver", "Stint", "Compound"]
    for keys, group in stint_laps.groupby(group_cols, dropna=False):
        group = group.sort_values("TyreLife")
        if len(group) < config.min_laps_per_stint:
            continue
        x = group["TyreLife"].astype(float).to_numpy()
        y = group["LapTimeSeconds"].astype(float).to_numpy()
        if np.unique(x).size < 2:
            continue
        slope, intercept = np.polyfit(x, y, 1)
        rows.append(
            {
                "Session": keys[0],
                "Team": keys[1],
                "Driver": keys[2],
                "Stint": keys[3],
                "Compound": keys[4],
                "laps": len(group),
                "deg_slope_s_per_lap": float(slope),
                "intercept_s": float(intercept),
            }
        )
    return pd.DataFrame(rows)


def merge_deployment_with_degradation(deployment: pd.DataFrame, degradation: pd.DataFrame) -> pd.DataFrame:
    if deployment.empty or degradation.empty:
        return pd.DataFrame()
    lap_avg = (
        deployment.groupby(["Session", "Team", "Driver", "LapNumber"], dropna=False)
        .agg(
            reference_speed_kmh=("reference_speed_kmh", "mean"),
            derating_duration_ms=("derating_duration_ms", "mean"),
        )
        .reset_index()
    )
    return degradation.merge(
        lap_avg.groupby(["Session", "Team", "Driver"], dropna=False)
        .agg(
            deployment_reference_speed_kmh=("reference_speed_kmh", "mean"),
            deployment_derating_duration_ms=("derating_duration_ms", "mean"),
        )
        .reset_index(),
        on=["Session", "Team", "Driver"],
        how="left",
    )
