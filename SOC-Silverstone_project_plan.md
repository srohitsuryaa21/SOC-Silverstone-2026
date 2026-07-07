# SOC-Silverstone
### Battery Deployment & Tyre Degradation Analysis — 2026 British Grand Prix (Quali / Sprint / Race)

---

## 1. Scope

Compare **teammate pairs** across all three sessions (Sprint Quali if run, Sprint, Quali, Race) at Silverstone 2026 to answer:
- Who deployed battery (electrical energy) more efficiently vs who got "clipped"/derated more?
- Does aggressive battery deployment correlate with faster tyre degradation, or is it independent?
- One clean 3-line conclusion per driver-pair / overall.

**Important constraint:** F1 does not publish raw battery/ERS/state-of-charge telemetry in 2026 — confirmed absent from the official timing feed (and therefore from FastF1). Everything below is an **inferred proxy methodology**, not direct battery data. Frame all outputs as "inferred deployment" / "derating signature," not "battery %."

---

## 2. Data to Pull (FastF1)

For 2026 Silverstone, `event = 'Great Britain'`:

| Session | FastF1 identifier | Load with |
|---|---|---|
| Sprint Qualifying | `'SQ'` | `session.load(telemetry=True, weather=True, messages=True)` |
| Sprint Race | `'S'` | same |
| Qualifying | `'Q'` | same |
| Race | `'R'` | same |

For each session pull:
- `session.laps` — lap times, sector times, compound, tyre life, pit laps
- `lap.get_telemetry()` per lap — Speed, Throttle, Brake, RPM, Gear, X/Y (per driver, per lap — not just fastest lap, since deployment strategy changes lap to lap)
- `session.get_circuit_info()` — corner numbers/distances, to mark straight sections (Hangar Straight, Wellington Straight, Copse–Maggotts–Becketts run, National Pit Straight)
- `session.weather_data` — track temp (affects tyre deg baseline, needed to isolate battery effect from thermal effect)

Cache everything locally (`fastf1.Cache.enable_cache(...)`) — full weekend telemetry is large.

---

## 3. Teammate Pairs to Compare

Pull results first to confirm final 2026 grid pairings, then run the same pipeline per pair, e.g.:
- Ferrari: Leclerc vs Hamilton
- Mercedes: Russell vs Antonelli
- Red Bull: Verstappen vs (teammate)
- McLaren, Aston Martin, etc. — same treatment

---

## 4. Inferring "Battery Deployment" (the core method)

Since there's no direct channel, deployment/derating shows up as a **speed anomaly relative to throttle**:

1. Identify straights via circuit_info + GPS heading (long constant-heading, high-speed zones).
2. On each straight, plot Speed vs Distance with Throttle overlaid.
3. **Derating signature** = throttle at 100% but speed plateaus or dips mid-straight instead of rising monotonically. Mark the distance-into-straight where this happens and how long it lasts (duration = severity proxy).
4. **Deployment efficiency proxy** = speed reached at a fixed reference point on each straight (e.g. 100m before braking zone) — earlier/higher speed at that point without a derating dip = better managed deployment.
5. Do this per lap, per driver, then average within a session and compare teammates directly (same car, so any gap in this metric is driver/setup/strategy, not machinery).

---

## 5. Tyre Degradation Cross-Reference

1. From `session.laps`, get lap time vs `TyreLife` per stint per compound.
2. Fit a simple linear (or 2nd-order) degradation slope per stint per driver.
3. Correlate degradation slope against the deployment-efficiency proxy from Section 4 (per stint average) — scatter plot, one point per stint, teammates in matching colors/markers.
4. Question to test: does the driver who deploys harder (less derating, higher exit speeds) also degrade tyres faster? Or are these uncorrelated (would suggest tyre deg is more about driving style/track position than raw energy use).

---

## 6. Graphs to Produce

| # | Graph | Purpose | Library note |
|---|---|---|---|
| 1 | Speed-Distance trace with Throttle overlay, per straight, teammates overlaid | Visually show derating signature side by side | matplotlib, use FastF1 team colors |
| 2 | Track map colored by Speed (or by "derating flag") using GPS X/Y | Show *where* on track deployment struggles happen | FastF1 built-in track-map coloring |
| 3 | Bar/box plot: derating duration (ms) per driver, faceted by session (SQ/S/Q/R) | Compare consistency and session-to-session change | matplotlib/seaborn |
| 4 | Line plot: lap time vs TyreLife per stint per compound, teammates overlaid | Tyre degradation slope comparison | matplotlib |
| 5 | Scatter: deployment-efficiency proxy (x) vs tyre-deg slope (y), one point per stint, colored by driver | Core correlation question in Section 5 | matplotlib/seaborn, add regression line |
| 6 | Session-over-session summary heatmap or grouped bar: each driver's deployment-efficiency score across SQ/S/Q/R | Did anyone improve/worsen as weekend progressed | seaborn heatmap |

Optional bonus: interactive Plotly version of #5 and #2 if you want to explore rather than just present.

---

## 7. Output Format

- Notebook or script per session, then one combined "cross-session summary" notebook.
- End with a **3-line conclusion per teammate pair**, e.g.:
  1. Who managed deployment better and by roughly how much (quantify: ms/lap or km/h at reference point).
  2. Whether that translated into a tyre-deg cost or benefit.
  3. One-line verdict on which driver "won" the energy-management battle this weekend.

---

## 8. Caveats to State in the Writeup

- All battery/deployment figures are **inferred from speed/throttle telemetry**, not measured directly — F1 withholds ERS data from the public feed in 2026.
- Track evolution, fuel load, and DRS/active-aero (X-mode/Z-mode) also affect straight-line speed — try to control for these (e.g. compare early-stint laps only, or same lap number across teammates) so you're not attributing an aero or fuel effect to "battery."
- Sprint sessions are shorter/lower fuel — don't directly average Sprint and Race numbers together without noting the difference.
