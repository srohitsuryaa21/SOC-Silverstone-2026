from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def _prepare_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def plot_derating_bars(metrics: pd.DataFrame, out_dir: Path) -> Path | None:
    if metrics.empty:
        return None
    _prepare_dir(out_dir)
    path = out_dir / "derating_duration_by_driver.png"
    plt.figure(figsize=(14, 7))
    sns.barplot(data=metrics, x="Driver", y="derating_duration_ms", hue="Session", errorbar="sd")
    plt.ylabel("Mean inferred derating duration (ms)")
    plt.title("Inferred derating duration by driver and session")
    plt.tight_layout()
    plt.savefig(path, dpi=180)
    plt.close()
    return path


def plot_speed_distance_traces(samples: dict[tuple[str, str, str, str], pd.DataFrame], out_dir: Path) -> list[Path]:
    if not samples:
        return []
    _prepare_dir(out_dir)
    paths: list[Path] = []
    for session, team, straight, group in _sample_groups(samples):
        path = out_dir / f"speed_trace_{session}_{_slug(team)}_{_slug(straight)}.png"
        fig, ax_speed = plt.subplots(figsize=(11, 6))
        ax_throttle = ax_speed.twinx()
        for driver, sample in group:
            ax_speed.plot(sample["Distance"], sample["Speed"], label=f"{driver} speed")
            ax_throttle.plot(
                sample["Distance"],
                sample["Throttle"],
                linestyle="--",
                alpha=0.45,
                label=f"{driver} throttle",
            )
        ax_speed.set_title(f"{session} - {team} - {straight}")
        ax_speed.set_xlabel("Distance (m)")
        ax_speed.set_ylabel("Speed (km/h)")
        ax_throttle.set_ylabel("Throttle (%)")
        speed_handles, speed_labels = ax_speed.get_legend_handles_labels()
        throttle_handles, throttle_labels = ax_throttle.get_legend_handles_labels()
        ax_speed.legend(speed_handles + throttle_handles, speed_labels + throttle_labels, loc="best")
        fig.tight_layout()
        fig.savefig(path, dpi=180)
        plt.close(fig)
        paths.append(path)
    return paths


def plot_track_speed_maps(samples: dict[tuple[str, str, str], pd.DataFrame], out_dir: Path) -> list[Path]:
    if not samples:
        return []
    _prepare_dir(out_dir)
    paths: list[Path] = []
    for (session, team, driver), sample in samples.items():
        if not {"X", "Y", "Speed"}.issubset(sample.columns):
            continue
        path = out_dir / f"track_speed_{session}_{_slug(team)}_{driver}.png"
        plt.figure(figsize=(8, 8))
        scatter = plt.scatter(sample["X"], sample["Y"], c=sample["Speed"], s=6, cmap="viridis")
        plt.axis("equal")
        plt.axis("off")
        plt.title(f"{session} - {team} - {driver} speed map")
        plt.colorbar(scatter, label="Speed (km/h)")
        plt.tight_layout()
        plt.savefig(path, dpi=180)
        plt.close()
        paths.append(path)
    return paths


def plot_tyre_degradation_lines(stints: pd.DataFrame, out_dir: Path) -> Path | None:
    if stints.empty:
        return None
    _prepare_dir(out_dir)
    path = out_dir / "lap_time_vs_tyre_life.png"
    grid = sns.relplot(
        data=stints,
        x="TyreLife",
        y="LapTimeSeconds",
        hue="Driver",
        col="Session",
        row="Compound",
        kind="line",
        marker="o",
        facet_kws={"sharex": False, "sharey": False},
        height=3.2,
        aspect=1.25,
    )
    grid.set_axis_labels("Tyre life (laps)", "Lap time (s)")
    grid.fig.suptitle("Lap time vs tyre life by compound and session", y=1.02)
    grid.tight_layout()
    grid.savefig(path, dpi=180)
    plt.close(grid.fig)
    return path


def plot_deployment_tyre_scatter(merged: pd.DataFrame, out_dir: Path) -> Path | None:
    if merged.empty:
        return None
    _prepare_dir(out_dir)
    path = out_dir / "deployment_vs_tyre_degradation.png"
    plt.figure(figsize=(10, 7))
    sns.scatterplot(
        data=merged,
        x="deployment_reference_speed_kmh",
        y="deg_slope_s_per_lap",
        hue="Driver",
        style="Session",
        s=90,
    )
    sns.regplot(
        data=merged,
        x="deployment_reference_speed_kmh",
        y="deg_slope_s_per_lap",
        scatter=False,
        color="black",
        line_kws={"linewidth": 1},
    )
    plt.xlabel("Deployment efficiency proxy: mean reference speed (km/h)")
    plt.ylabel("Tyre degradation slope (s/lap)")
    plt.title("Inferred deployment proxy vs tyre degradation")
    plt.tight_layout()
    plt.savefig(path, dpi=180)
    plt.close()
    return path


def plot_session_heatmap(summary: pd.DataFrame, out_dir: Path) -> Path | None:
    if summary.empty:
        return None
    _prepare_dir(out_dir)
    path = out_dir / "session_deployment_heatmap.png"
    pivot = summary.pivot_table(
        index="Driver",
        columns="Session",
        values="reference_speed_kmh",
        aggfunc="mean",
    )
    plt.figure(figsize=(8, max(5, len(pivot) * 0.35)))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap="viridis")
    plt.title("Deployment efficiency proxy by session")
    plt.xlabel("Session")
    plt.ylabel("Driver")
    plt.tight_layout()
    plt.savefig(path, dpi=180)
    plt.close()
    return path


def _slug(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in str(value)).strip("_")


def _sample_groups(samples: dict[tuple[str, str, str, str], pd.DataFrame]):
    grouped: dict[tuple[str, str, str], list[tuple[str, pd.DataFrame]]] = {}
    for (session, team, driver, straight), sample in samples.items():
        grouped.setdefault((session, team, straight), []).append((driver, sample))
    for key, value in grouped.items():
        if len(value) >= 2:
            yield key[0], key[1], key[2], value
