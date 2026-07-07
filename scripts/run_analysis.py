from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from soc_silverstone.config import load_config  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run SOC-Silverstone analysis.")
    parser.add_argument("--config", default="configs/silverstone_2026.yaml", help="Path to YAML config.")
    parser.add_argument("--sessions", nargs="*", help="Optional session codes to run, e.g. Q R.")
    parser.add_argument("--strict", action="store_true", help="Fail instead of skipping unavailable sessions.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    cfg = load_config(args.config)

    matplotlib_config_dir = cfg.cache_dir.parent / "matplotlib"
    matplotlib_config_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(matplotlib_config_dir))

    import pandas as pd

    from soc_silverstone.data import iter_lap_telemetry, load_session, teammate_pairs
    from soc_silverstone.deployment import analyze_lap_straights, deployment_summary
    from soc_silverstone.plots import (
        plot_deployment_tyre_scatter,
        plot_derating_bars,
        plot_session_heatmap,
        plot_speed_distance_traces,
        plot_track_speed_maps,
        plot_tyre_degradation_lines,
    )
    from soc_silverstone.report import write_report
    from soc_silverstone.tyres import degradation_slopes, merge_deployment_with_degradation, stint_table

    sessions = args.sessions if args.sessions else cfg.sessions

    cfg.processed_dir.mkdir(parents=True, exist_ok=True)
    cfg.figure_dir.mkdir(parents=True, exist_ok=True)
    cfg.report_dir.mkdir(parents=True, exist_ok=True)

    all_deployment = []
    all_stints = []
    trace_samples = {}
    lap_map_samples = {}

    for session_code in sessions:
        print(f"Loading {cfg.year} {cfg.event} {session_code}")
        try:
            session = load_session(cfg.year, cfg.event, session_code, cfg.cache_dir)
        except Exception as exc:
            if args.strict:
                raise
            print(f"Skipping {session_code}: {exc}")
            continue
        pairs = teammate_pairs(session)
        team_by_driver = {driver: team for team, drivers in pairs.items() for driver in drivers}
        drivers = sorted(team_by_driver)

        print(f"Found {len(pairs)} teammate pairs: {pairs}")
        for driver, lap_number, telemetry in iter_lap_telemetry(session, drivers):
            lap_metrics = analyze_lap_straights(telemetry, cfg.straights, cfg.telemetry)
            if lap_metrics.empty:
                continue
            lap_metrics["Session"] = session_code
            lap_metrics["Team"] = team_by_driver.get(driver)
            all_deployment.append(lap_metrics)

            team = team_by_driver.get(driver)
            lap_key = (session_code, team, driver)
            if team and lap_key not in lap_map_samples and {"X", "Y", "Speed"}.issubset(telemetry.columns):
                lap_map_samples[lap_key] = telemetry.copy()
            for straight in cfg.straights:
                sample_key = (session_code, team, driver, straight.name)
                if team and sample_key not in trace_samples:
                    segment = telemetry[
                        (telemetry["Distance"] >= straight.start_m)
                        & (telemetry["Distance"] <= straight.end_m)
                    ].copy()
                    if len(segment) >= cfg.telemetry.min_points_per_straight:
                        trace_samples[sample_key] = segment

        stints = stint_table(session, team_by_driver, cfg.tyres)
        if not stints.empty:
            stints = stints.copy()
            stints["Session"] = session_code
            all_stints.append(stints)

    deployment = pd.concat(all_deployment, ignore_index=True) if all_deployment else pd.DataFrame()
    stints = pd.concat(all_stints, ignore_index=True) if all_stints else pd.DataFrame()
    degradation = degradation_slopes(stints, cfg.tyres) if not stints.empty else pd.DataFrame()
    summary = deployment_summary(deployment)
    merged = merge_deployment_with_degradation(deployment, degradation)

    deployment.to_csv(cfg.processed_dir / "deployment_lap_straight_metrics.csv", index=False)
    summary.to_csv(cfg.processed_dir / "deployment_summary.csv", index=False)
    stints.to_csv(cfg.processed_dir / "stint_laps.csv", index=False)
    degradation.to_csv(cfg.processed_dir / "tyre_degradation_slopes.csv", index=False)
    merged.to_csv(cfg.processed_dir / "deployment_tyre_merged.csv", index=False)

    figures = [
        path
        for path in [
            plot_derating_bars(deployment, cfg.figure_dir),
            plot_tyre_degradation_lines(stints, cfg.figure_dir),
            plot_deployment_tyre_scatter(merged, cfg.figure_dir),
            plot_session_heatmap(summary, cfg.figure_dir),
        ]
        if path is not None
    ]
    figures.extend(plot_speed_distance_traces(trace_samples, cfg.figure_dir))
    figures.extend(plot_track_speed_maps(lap_map_samples, cfg.figure_dir))
    report_path = write_report(cfg.report_dir / "summary.md", summary, merged, figures)

    print(f"Wrote processed tables to {cfg.processed_dir}")
    print(f"Wrote figures to {cfg.figure_dir}")
    print(f"Wrote report to {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
