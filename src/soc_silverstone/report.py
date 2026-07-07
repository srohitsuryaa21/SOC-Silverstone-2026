from __future__ import annotations

from pathlib import Path

import pandas as pd


def teammate_conclusions(summary: pd.DataFrame, merged: pd.DataFrame) -> list[str]:
    if summary.empty:
        return ["No deployment metrics were generated."]

    lines: list[str] = []
    for (session, team), group in summary.groupby(["Session", "Team"], dropna=False):
        driver_score = (
            group.groupby("Driver")
            .agg(
                reference_speed_kmh=("reference_speed_kmh", "mean"),
                derating_duration_ms=("derating_duration_ms", "mean"),
            )
            .sort_values("reference_speed_kmh", ascending=False)
        )
        if len(driver_score) < 2:
            continue
        first, second = driver_score.index[:2]
        speed_gap = driver_score.iloc[0]["reference_speed_kmh"] - driver_score.iloc[1]["reference_speed_kmh"]
        first_derate = driver_score.loc[first, "derating_duration_ms"]
        second_derate = driver_score.loc[second, "derating_duration_ms"]

        tyre_line = "Tyre degradation comparison was unavailable for this session."
        if not merged.empty:
            tyre = merged[(merged["Session"] == session) & (merged["Team"] == team)]
            tyre_avg = tyre.groupby("Driver")["deg_slope_s_per_lap"].mean().dropna()
            if first in tyre_avg.index and second in tyre_avg.index:
                tyre_line = (
                    f"{first} tyre-deg slope averaged {tyre_avg.loc[first]:.3f} s/lap; "
                    f"{second} averaged {tyre_avg.loc[second]:.3f} s/lap."
                )

        lines.extend(
            [
                f"### {session} - {team}",
                f"1. {first} led the inferred deployment proxy by {speed_gap:.2f} km/h at reference points; inferred derating averaged {first_derate:.0f} ms for {first} and {second_derate:.0f} ms for {second}.",
                f"2. {tyre_line}",
                f"3. Verdict: {first} currently wins the inferred energy-management comparison for this session.",
                "",
            ]
        )
    return lines


def write_report(
    path: Path,
    summary: pd.DataFrame,
    merged: pd.DataFrame,
    figures: list[Path],
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# SOC-Silverstone Summary",
        "",
        "All deployment figures are inferred from public speed/throttle telemetry. They are not raw ERS or battery state-of-charge values.",
        "",
        "## Key Figures",
        "",
    ]
    if figures:
        overview = [
            figure
            for figure in figures
            if not figure.name.startswith(("speed_trace_", "track_speed_"))
        ]
        trace_count = sum(figure.name.startswith("speed_trace_") for figure in figures)
        map_count = sum(figure.name.startswith("track_speed_") for figure in figures)
        lines.extend([f"- `{figure}`" for figure in overview])
        if trace_count:
            lines.append(f"- `{trace_count}` teammate speed/throttle trace figures in `outputs/figures/`")
        if map_count:
            lines.append(f"- `{map_count}` representative track speed maps in `outputs/figures/`")
    else:
        lines.append("- No figures generated.")
    lines.extend(["", "## Teammate Conclusions", ""])
    lines.extend(teammate_conclusions(summary, merged))
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
