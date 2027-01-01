"""Export the result tables the results page reads. Exploratory.

Run:  PYTHONPATH=src uv run python dashboard/export.py
"""
import re
from pathlib import Path

import pandas as pd

from model.baseline import PROCESSED, ROOT, STRETCH

OUT = ROOT / "dashboard" / "data"
order = {t: (d, i, f"{a} → {b}") for d, segs in STRETCH.items() for i, (t, a, b) in enumerate(segs)}

# 1. Weekday profile (all 175 weekdays) with the volume-delay fit (training months).
p = pd.read_parquet(PROCESSED / "baseline_profile.parquet")
f = pd.read_parquet(PROCESSED / "train_fit_predictions.parquet")[["tid", "tod_min", "speed_vdf"]]
p = p.merge(f, on=["tid", "tod_min"])
p["segment"] = [f"{order[t][0].capitalize()}: {order[t][2]}" for t in p["tid"]]
p["seg_order"] = [(0 if order[t][0] == "northbound" else 10) + order[t][1] for t in p["tid"]]
p = p.sort_values(["seg_order", "tod_min"])
p[["segment", "seg_order", "tod_min", "speed_median", "speed_p25", "speed_p75", "speed_vdf", "n_days"]].round(2).to_csv(OUT / "profile.csv", index=False)

# 2. Held-out errors.
h = pd.read_parquet(PROCESSED / "heldout_errors.parquet")
h["naive_pct"] = h["naive_abs_err"] / h["speed_kmh"]
h["vdf_pct"] = h["vdf_abs_err"] / h["speed_kmh"]
by_hour = h.groupby(h["tod_min"] // 60)[["naive_abs_err", "vdf_abs_err"]].mean().round(3)
by_hour.index.name = "hour"
by_hour.rename(columns={"naive_abs_err": "naive_mae", "vdf_abs_err": "vdf_mae"}).to_csv(OUT / "heldout_by_hour.csv")
overall = pd.DataFrame([
    {"rung": "Naive profile", "tuned": 0, "mae": h["naive_abs_err"].mean(), "mape_pct": 100 * h["naive_pct"].mean()},
    {"rung": "Volume-delay", "tuned": 58, "mae": h["vdf_abs_err"].mean(), "mape_pct": 100 * h["vdf_pct"].mean()},
]).round(3)
overall["days"] = h["date"].nunique()
overall.to_csv(OUT / "heldout_overall.csv", index=False)

# 3. Car-free days on the Caracas stretch, from the generated results table.
rows = []
text = (ROOT / "docs" / "perturbed-results.md").read_text(encoding="utf-8")
for line in text.splitlines():
    m = re.match(r"\| (\d{4}-\d\d-\d\d) \| (.+?) \| (\d+) \| ([\d.]+) km/h \| ([\d.]+)% \| ([+-][\d.]+) \| ([\d.]+) km/h \|", line)
    if m:
        d, name, n, mae, mape, bias, med = m.groups()
        rows.append({"id": f"{d} · {name}", "day": d, "prediction": name, "mae": float(mae),
                     "mape_pct": float(mape), "median_predicted": float(med)})
assert len(rows) == 8
obs = dict(re.findall(r"\*\*(\d{4}-\d\d-\d\d):\*\* .*?observed median speed ([\d.]+) km/h", text))
assert len(obs) == 2
for r in rows:
    r["median_observed"] = float(obs[r["day"]])
pd.DataFrame(rows).to_csv(OUT / "carfree_caracas.csv", index=False)

# 4. Car-free-day screen across corridors.
s = pd.read_parquet(PROCESSED / "carfree_screen.parquet")
s = s[s["segments"] >= 4].copy()
s["year"] = [d.year for d in s["car_free_day"]]
s["change_pct"] = (100 * s["speed_change"]).round(2)
s["id"] = s["corridor"] + " " + s["year"].astype(str)
s[["id", "corridor", "year", "segments", "profile_speed", "observed_speed", "change_pct", "mae", "threshold", "responded"]].round(2).to_csv(OUT / "corridor_screen.csv", index=False)
for f in sorted(OUT.glob("*.csv")):
    print(f.name, sum(1 for _ in f.open()) - 1, f.stat().st_size)

# 5. Calle 134 simulation (exploratory): scores, hourly speeds and vehicle tracks.
import numpy as np  # noqa: E402

from model.uxsim_cl134 import DIRECTIONS  # noqa: E402

sc = pd.read_parquet(PROCESSED / "uxsim_cl134_scores.parquet")
sc["free_flow"] = sc["free_flow"].map({"day": "Fastest daytime hour", "night": "Night speed"})
sc["case"] = "February " + sc["case"].str[:4]
sc["id"] = sc["case"].str[-4:] + " · " + sc["free_flow"] + " · " + sc["days"] + " · " + sc["prediction"]
sc[["id", "case", "free_flow", "days", "n_days", "prediction", "mae", "mape_pct", "median_pred", "median_obs"]].round(2).to_csv(OUT / "sim_scores.csv", index=False)

hr = pd.read_parquet(PROCESSED / "uxsim_cl134_hourly.parquet")
hr = hr[hr["case"] == "2019-02-07"].copy()
hr["id"] = hr["tid"].astype(str) + " " + hr["hour"].astype(str)
hr[["id", "direction", "seg_order", "segment", "length_m", "hour", "measured_normal", "sim_normal", "measured_carfree", "sim_carfree"]].round(2).to_csv(OUT / "sim_hourly.csv", index=False)

# Tracks: one row per simulated platoon (5 vehicles), every second platoon,
# 06:00-20:00, position every 30 s in metres from the start of its direction.
STEP, T0, T1 = 30, 6 * 3600, 20 * 3600
rows = []
for scen in ["normal", "carfree"]:
    tr = pd.read_parquet(PROCESSED / f"uxsim_cl134_tracks_{scen}.parquet")
    tr = tr[(tr["t"] >= T0) & (tr["t"] < T1) & (tr["t"] % STEP == 0) & (tr["name"].astype(int) % 2 == 0)]
    for d, tids in DIRECTIONS.items():
        hrd = hr[hr["direction"] == d].drop_duplicates("tid").set_index("tid")["length_m"]
        start = dict(zip(tids, np.r_[0, np.cumsum([hrd[t] for t in tids])[:-1]]))
        sub = tr[tr["tid"].isin(tids)].copy()
        sub["pos"] = (sub["tid"].map(start) + sub["x"]).round().astype(int)
        sub["k"] = ((sub["t"] - T0) // STEP).astype(int)
        for name, g in sub.sort_values("k").groupby("name"):
            k = g["k"].to_numpy()
            # A platoon is logged at every step while it is on the corridor.
            if len(k) < 2 or (np.diff(k) != 1).any():
                continue
            rows.append({"scenario": scen, "direction": d, "k0": int(k[0]),
                         "pos": " ".join(map(str, g["pos"]))})
pd.DataFrame(rows).to_csv(OUT / "sim_tracks.csv", index=False)

# 6. City-wide measured speeds for the map: normal weekday against car-free day.
# Measurements only, no model. Hourly means 06:00-20:00 per sensor segment.
import json  # noqa: E402

from model.carfree_screen import CAR_FREE, MIN_NORMAL_DAYS, load  # noqa: E402

HOURS = list(range(6, 20))
obs = load()
geo = [json.loads(line) for line in (ROOT / "data" / "raw" / "bitcarrier_geometry" / "segments.jsonl").open()]
rows = []
for cf in CAR_FREE:
    month = obs[[d.year == cf.year and d.month == cf.month for d in obs["date"]]]
    normal = month[(month["day_type"] == "weekday") & ~month["date"].isin(CAR_FREE)]
    cell = normal.groupby(["tid", "hour"])["speed_kmh"].agg(["median", "count"])
    prof = cell["median"].where(cell["count"] >= MIN_NORMAL_DAYS).unstack("hour").reindex(columns=HOURS)
    day = month[month["date"] == cf].groupby(["tid", "hour"])["speed_kmh"].mean().unstack("hour").reindex(columns=HOURS)
    fmt = lambda r: " ".join("-" if pd.isna(v) else f"{v:.1f}" for v in r)  # noqa: E731
    for tid in sorted(set(prof.dropna(how="all").index) | set(day.dropna(how="all").index)):
        rows.append({"id": f"{tid} {cf.year}", "tid": tid, "year": cf.year, "car_free_day": str(cf),
                     "normal_days": int(normal["date"].nunique()),
                     "normal": fmt(prof.loc[tid]) if tid in prof.index else fmt([float("nan")] * 14),
                     "carfree": fmt(day.loc[tid]) if tid in day.index else fmt([float("nan")] * 14)})
speeds = pd.DataFrame(rows)
speeds.to_csv(OUT / "city_speeds.csv", index=False)
used = set(speeds["tid"])
pd.DataFrame([{"tid": g["TID"], "road": g["NAME_FROM"], "towards": g["NAME_TO"], "length_m": g["DISTANCE"],
               "path": "|".join(" ".join(f"{x:.5f},{y:.5f}" for x, y in p) for p in g["paths"])}
              for g in geo if g["TID"] in used]).to_csv(OUT / "city_segments.csv", index=False)
print("city map:", len(speeds), "speed rows,", len(used), "segments with speeds,",
      len(used - {g["TID"] for g in geo}), "of them without a shape")
