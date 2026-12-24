<img src="demo/logo.svg" width="76" height="76" alt="">

# Silverstone 2026

**[Try the live demo](https://srohitsuryaa21.github.io/SOC-Silverstone-2026/)**

Did drivers who carried more speed down the straights also lose pace faster as their tyres aged?

Across **90 stints** at the British Grand Prix, the correlation was close to zero. Split the weekend into sessions and the picture changes. The sprint and the race even point in opposite directions.

[Interactive analysis](https://rohitsuryaa.com/work/silverstone-telemetry/) · [Stint data](data/processed/deployment_tyre_merged.csv) · [Driver comparisons](outputs/reports/summary.md)

![Pearson correlation between reference speed and lap time slope. Sprint qualifying −0.36, sprint −0.55, race +0.21, all sessions −0.04.](docs/sessions.svg)

A positive value means that higher reference speeds tended to go with lap times rising faster as the tyres aged. The pooled figure also includes one qualifying stint. One observation can’t give a separate qualifying correlation.

## What I could measure

FastF1’s public channels don’t include battery state of charge. I used speed near the end of four sections of the circuit as a rough indicator of deployment. A tow, a different setup or a better corner exit could also explain a speed advantage.

- **Speed.** [The telemetry code](src/soc_silverstone/deployment.py) interpolates speed 100 metres before the end of each configured section. It also flags times when throttle is at least 98% and speed levels off or falls.
- **Pace.** [The stint calculation](src/soc_silverstone/tyres.py) fits lap time against tyre age after excluding pit entry, pit exit and deleted laps. A stint needs at least four usable laps and two distinct tyre ages.
- **Comparison.** Each stint gets a lap time slope and the driver’s average reference speed for that session. Drivers with several stints contribute several points with the same speed estimate.

The [scatter plot](outputs/figures/deployment_vs_tyre_degradation.png) shows several extreme slopes. Traffic and race interruptions can move lap times sharply. I’d separate those laps before drawing a conclusion about battery use or tyre wear.

## Check the result without downloading telemetry

Run this from the repository root with pandas installed. The final row includes all four sessions.

```python
import pandas as pd

stints = pd.read_csv("data/processed/deployment_tyre_merged.csv")
speed = "deployment_reference_speed_kmh"
slope = "deg_slope_s_per_lap"

for code, group in stints.groupby("Session"):
    if len(group) > 1:
        print(code, len(group), round(group[speed].corr(group[slope]), 2))
print("All", len(stints), round(stints[speed].corr(stints[slope]), 2))
```

## Rebuild the weekend

Use Python 3.11+ in a virtual environment. The first run needs network access for FastF1.

```sh
python -m pip install -r requirements.txt
python scripts/run_analysis.py --config configs/silverstone_2026.yaml --strict
```

The [configuration](configs/silverstone_2026.yaml) defines the four distance windows, thresholds, cache and output paths. The [runner](scripts/run_analysis.py) rebuilds the CSVs, figures and report. To study just the race, add `--sessions R`. A partial run writes to the same output paths, so use a separate config if you want to keep both runs.

[Project plan](SOC-Silverstone_project_plan.md) · [Straight-by-straight measurements](data/processed/deployment_lap_straight_metrics.csv) · [Individual laps](data/processed/stint_laps.csv)
