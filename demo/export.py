"""Bundle the processed CSVs for the browser demo. Run: python demo/export.py"""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
P = HERE.parent / "data" / "processed"
stints, laps, dep = (pd.read_csv(P / f) for f in ("deployment_tyre_merged.csv", "stint_laps.csv", "deployment_summary.csv"))
laps = laps.dropna(subset=["LapTimeSeconds", "TyreLife", "Stint"])
laps["pit"] = (laps.PitInTime.notna() | laps.PitOutTime.notna() | (laps.Deleted.astype(str) == "True")).astype(int)
data = {
    "stints": [[r.Session, r.Team, r.Driver, int(r.Stint), r.Compound, int(r.laps), round(r.deg_slope_s_per_lap, 4),
                round(r.intercept_s, 3), round(r.deployment_reference_speed_kmh, 2), round(r.deployment_derating_duration_ms)]
               for r in stints.itertuples()],
    "laps": [[r.Session, r.Team, r.Driver, int(r.LapNumber), int(r.Stint), r.Compound, int(r.TyreLife),
              r.LapTimeSeconds, r.pit] for r in laps.itertuples()],
    "straights": [[r.Session, r.Team, r.Driver, r.straight, int(r.laps), round(r.reference_speed_kmh, 2),
                   round(r.max_speed_kmh, 1), round(r.derating_duration_ms)] for r in dep.dropna().itertuples()],
}
(HERE / "data.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
print({k: len(v) for k, v in data.items()})
