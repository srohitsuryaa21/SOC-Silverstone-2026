# SOC-Silverstone

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastF1](https://img.shields.io/badge/Data-FastF1-E10600?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Analysis%20Complete-2E8B57?style=for-the-badge)

Battery deployment and tyre degradation analysis for the **2026 British Grand Prix at Silverstone**, using FastF1 public telemetry.

> Important: F1 does not publish raw ERS state-of-charge or battery deployment channels. This project uses an **inferred deployment proxy** from speed, throttle, and distance behavior on straights.

## Headline Result

Inferred deployment efficiency and tyre degradation were effectively independent across the weekend (`r = -0.04`). The strongest teammate advantages on the deployment proxy came from **Antonelli**, **Norris**, **Gasly**, and **Leclerc**.

![Deployment proxy vs tyre degradation](outputs/figures/deployment_vs_tyre_degradation.png)

## Quick Links

- [Project Plan](SOC-Silverstone_project_plan.md)
- [Analysis Script](scripts/run_analysis.py)
- [Configuration](configs/silverstone_2026.yaml)
- [Full Generated Summary](outputs/reports/summary.md)
- [Key Graph](outputs/figures/deployment_vs_tyre_degradation.png)

## Key Findings

| Question | Short Answer |
|---|---|
| Did harder inferred deployment increase tyre degradation? | No clear relationship. Correlation was almost zero (`r = -0.04`). |
| Who had the strongest teammate deployment edge? | Antonelli over Russell (`+7.89 km/h`), Norris over Piastri (`+5.35 km/h`), Gasly over Colapinto (`+3.63 km/h`), Leclerc over Hamilton (`+2.78 km/h`). |
| Top overall deployment proxy averages | Antonelli (`250.93 km/h`), Norris (`250.32 km/h`), Bortoleto (`249.10 km/h`), Hulkenberg (`248.56 km/h`). |
| Main caveat | Deployment is inferred from public telemetry, not measured battery state. |

## Final Conclusion

Silverstone 2026 showed deployment behavior as more of a straight-line execution and setup differentiator than a direct tyre-degradation driver. The clearest teammate wins on the inferred deployment proxy were Antonelli, Norris, Gasly, and Leclerc, while tyre degradation stayed mostly independent.

<details>
<summary><strong>Methodology</strong></summary>

1. Load Sprint Qualifying, Sprint, Qualifying, and Race data with FastF1.
2. Identify key Silverstone straights from configurable distance windows.
3. Detect inferred derating where throttle is near 100% but speed plateaus or drops.
4. Measure deployment proxy as speed at a fixed reference point before braking.
5. Fit tyre degradation as lap-time slope versus tyre life per stint.
6. Compare teammate pairs and correlate deployment proxy with tyre degradation.

</details>

<details>
<summary><strong>Generated Outputs</strong></summary>

| Output | Location |
|---|---|
| Processed deployment metrics | `data/processed/deployment_lap_straight_metrics.csv` |
| Deployment summary | `data/processed/deployment_summary.csv` |
| Tyre degradation slopes | `data/processed/tyre_degradation_slopes.csv` |
| Deployment vs tyre degradation graph | `outputs/figures/deployment_vs_tyre_degradation.png` |
| Full Markdown summary | `outputs/reports/summary.md` |

</details>

## Run Locally

```powershell
cd D:\SOC-Silverstone-2026
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\run_analysis.py --config configs\silverstone_2026.yaml
```

Run only one session:

```powershell
python scripts\run_analysis.py --config configs\silverstone_2026.yaml --sessions R
```

## Project Layout

```text
SOC-Silverstone-2026/
+-- configs/
|   +-- silverstone_2026.yaml
+-- scripts/
|   +-- run_analysis.py
+-- src/
|   +-- soc_silverstone/
+-- outputs/
|   +-- figures/
|   +-- reports/
+-- data/
|   +-- processed/
+-- SOC-Silverstone_project_plan.md
+-- requirements.txt
+-- README.md
```

## Notes

- The exact FastF1 event name is `British Grand Prix`, not `Great Britain`.
- Sprint sessions are included because FastF1 provided `SQ` and `S` for this event.
- Silverstone straight ranges are configurable in `configs/silverstone_2026.yaml`.
- Generated cache files stay local under `cache/` and are not intended for GitHub.
