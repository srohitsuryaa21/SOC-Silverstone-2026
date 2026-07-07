from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Straight, TelemetryConfig


def _elapsed_seconds(segment: pd.DataFrame) -> pd.Series:
    if "SessionTime" in segment.columns:
        return segment["SessionTime"].dt.total_seconds()
    if "Time" in segment.columns:
        return segment["Time"].dt.total_seconds()
    return pd.Series(np.arange(len(segment), dtype=float), index=segment.index)


def analyze_straight(
    telemetry: pd.DataFrame,
    straight: Straight,
    config: TelemetryConfig,
) -> dict[str, float | str | int | bool] | None:
    segment = telemetry[
        (telemetry["Distance"] >= straight.start_m) & (telemetry["Distance"] <= straight.end_m)
    ].copy()
    if len(segment) < config.min_points_per_straight:
        return None

    segment = segment.sort_values("Distance")
    elapsed = _elapsed_seconds(segment)
    dt = elapsed.diff().replace(0, np.nan)
    accel = segment["Speed"].diff() / dt
    rolling_delta = segment["Speed"].diff(config.rolling_window_samples)
    wot = segment["Throttle"] >= config.throttle_wot_threshold
    derating = wot & (
        (accel <= config.derating_accel_threshold_kmh_s)
        | (rolling_delta <= -abs(config.derating_speed_drop_kmh))
    )

    ref_distance = max(straight.start_m, straight.end_m - config.reference_before_end_m)
    reference_speed = float(np.interp(ref_distance, segment["Distance"], segment["Speed"]))
    duration_s = float(dt.where(derating).fillna(0).sum())

    if derating.any():
        first_derate_m = float(segment.loc[derating, "Distance"].iloc[0] - straight.start_m)
    else:
        first_derate_m = np.nan

    return {
        "straight": straight.name,
        "straight_start_m": straight.start_m,
        "straight_end_m": straight.end_m,
        "reference_distance_m": ref_distance,
        "reference_speed_kmh": reference_speed,
        "max_speed_kmh": float(segment["Speed"].max()),
        "mean_wot_throttle": float(segment.loc[wot, "Throttle"].mean()) if wot.any() else np.nan,
        "derating_duration_ms": duration_s * 1000.0,
        "first_derate_m": first_derate_m,
        "derating_flag": bool(derating.any()),
        "points": int(len(segment)),
    }


def analyze_lap_straights(
    telemetry: pd.DataFrame,
    straights: list[Straight],
    config: TelemetryConfig,
) -> pd.DataFrame:
    rows = []
    for straight in straights:
        row = analyze_straight(telemetry, straight, config)
        if row:
            rows.append(row)
    result = pd.DataFrame(rows)
    if not result.empty:
        result["Driver"] = telemetry["Driver"].iloc[0]
        result["LapNumber"] = int(telemetry["LapNumber"].iloc[0])
    return result


def deployment_summary(metrics: pd.DataFrame) -> pd.DataFrame:
    if metrics.empty:
        return metrics
    group_cols = ["Session", "Team", "Driver", "straight"]
    return (
        metrics.groupby(group_cols, dropna=False)
        .agg(
            laps=("LapNumber", "nunique"),
            reference_speed_kmh=("reference_speed_kmh", "mean"),
            max_speed_kmh=("max_speed_kmh", "mean"),
            derating_duration_ms=("derating_duration_ms", "mean"),
            derating_lap_rate=("derating_flag", "mean"),
        )
        .reset_index()
    )
