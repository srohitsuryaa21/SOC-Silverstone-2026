from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Straight:
    name: str
    start_m: float
    end_m: float


@dataclass(frozen=True)
class TelemetryConfig:
    throttle_wot_threshold: float = 98.0
    min_points_per_straight: int = 8
    derating_accel_threshold_kmh_s: float = 0.15
    derating_speed_drop_kmh: float = 0.5
    rolling_window_samples: int = 5
    reference_before_end_m: float = 100.0


@dataclass(frozen=True)
class TyreConfig:
    min_laps_per_stint: int = 4
    exclude_pit_in_out: bool = True


@dataclass(frozen=True)
class AnalysisConfig:
    year: int
    event: str
    sessions: list[str]
    cache_dir: Path
    processed_dir: Path
    figure_dir: Path
    report_dir: Path
    straights: list[Straight]
    telemetry: TelemetryConfig
    tyres: TyreConfig


def _path(value: str | Path, base_dir: Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else base_dir / path


def _coerce_scalar(value: str) -> Any:
    value = value.strip()
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value


def _fallback_load_project_yaml(text: str) -> dict[str, Any]:
    """Parse the limited YAML shape used by configs/silverstone_2026.yaml."""
    raw: dict[str, Any] = {}
    section: str | None = None
    current_straight: dict[str, Any] | None = None

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if not line.startswith(" "):
            key, _, value = stripped.partition(":")
            section = key
            if value.strip():
                raw[key] = _coerce_scalar(value)
                section = None
            elif key in {"sessions", "straights"}:
                raw[key] = []
            else:
                raw[key] = {}
            continue

        if section == "sessions" and stripped.startswith("- "):
            raw["sessions"].append(stripped[2:].strip())
            continue

        if section == "straights":
            if stripped.startswith("- "):
                current_straight = {}
                raw["straights"].append(current_straight)
                item = stripped[2:]
                key, _, value = item.partition(":")
                current_straight[key.strip()] = _coerce_scalar(value)
            elif current_straight is not None:
                key, _, value = stripped.partition(":")
                current_straight[key.strip()] = _coerce_scalar(value)
            continue

        if section in {"telemetry", "tyres"}:
            key, _, value = stripped.partition(":")
            raw[section][key.strip()] = _coerce_scalar(value)

    return raw


def _load_yaml_text(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    try:
        import yaml
    except ModuleNotFoundError:
        return _fallback_load_project_yaml(text)
    return yaml.safe_load(text)


def load_config(path: str | Path) -> AnalysisConfig:
    config_path = Path(path).resolve()
    base_dir = config_path.parents[1]
    raw: dict[str, Any] = _load_yaml_text(config_path)

    return AnalysisConfig(
        year=int(raw["year"]),
        event=str(raw["event"]),
        sessions=list(raw["sessions"]),
        cache_dir=_path(raw["cache_dir"], base_dir),
        processed_dir=_path(raw["processed_dir"], base_dir),
        figure_dir=_path(raw["figure_dir"], base_dir),
        report_dir=_path(raw["report_dir"], base_dir),
        straights=[Straight(**item) for item in raw["straights"]],
        telemetry=TelemetryConfig(**raw.get("telemetry", {})),
        tyres=TyreConfig(**raw.get("tyres", {})),
    )
