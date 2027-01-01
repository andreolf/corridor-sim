"""Build the data files the public site reads. Exploratory.

Copies the measured-speed tables and writes site/data/results.json from the
result files the pipeline produced. The page itself is site/index.html.

Run:  PYTHONPATH=src uv run python site/build.py
"""
import json
import shutil

import pandas as pd

from model.baseline import PROCESSED, ROOT
from model.carfree_screen import load
from model.citywide import HOURS, _weekdays, profile_of
from model.metro_scenario import FROZEN, PEAKS, SEGMENTS, SHARES, multiplier

OUT = ROOT / "site" / "data"
OUT.mkdir(parents=True, exist_ok=True)
for name in ("city_segments.csv", "city_speeds.csv"):
    shutil.copy(ROOT / "dashboard" / "data" / name, OUT / name)
shutil.copy(ROOT / "scenario" / "metro_line1_scenario.csv", OUT / "metro_scenario.csv")

# Typical February weekday per segment for each year with public data. The
# car-free days (7 Feb 2019, 6 Feb 2020) are left out; 2021 and 2022 had none
# in February. Cells with fewer than five days stay empty.
obs = load()
CAR_FREE = {2019: {7}, 2020: {6}, 2021: set(), 2022: set()}
year_rows, year_days = [], {}
for year, skip in CAR_FREE.items():
    days = [d for d in _weekdays(year, 2, skip) if (obs["date"] == d).any()]
    year_days[year] = len(days)
    prof = profile_of(obs[obs["date"].isin(days)])
    for tid, row in prof.iterrows():
        if row.notna().any():
            year_rows.append({"tid": int(tid), "year": year, "normal": " ".join(
                "-" if pd.isna(row[h]) else f"{row[h]:.1f}" for h in HOURS)})
pd.DataFrame(year_rows).to_csv(OUT / "city_years.csv", index=False)

# September 2022 (Bitcarrier sensors) beside September 2025 (Waze), the only
# public speeds found after 2022. Two instruments, so the comparison is
# exploratory; it is skipped, not invented, if the Waze file is not there.
WAZE = ROOT / "data" / "raw" / "waze_2025" / "velocidades_mixtas.jsonl"
sept = pd.read_csv(ROOT / "scenario" / "base_profile_2022-09.csv").pivot(index="tid", columns="hour", values="base_kmh")
metro_tids = set(pd.read_csv(ROOT / "scenario" / "metro_line1_scenario.csv")["tid"])
waze_summary, waze_rows = None, 0
if WAZE.exists():
    wz = pd.read_json(WAZE, lines=True)
    waze_rows = len(wz)
    wz = wz.dropna(subset=["hora", "vel_km_h"])
    wz = wz[wz["hora"].between(HOURS[0], HOURS[-1])].astype({"tid": "int64", "hora": "int64"})
    wz = wz.groupby(["tid", "hora"])["vel_km_h"].mean().unstack().reindex(columns=HOURS)
    both = sept.index.intersection(wz.index)
    fmt = lambda row: " ".join("-" if pd.isna(v) else f"{v:.1f}" for v in row)  # noqa: E731
    # Only the 2022 side is written out road by road. The Waze layer states no
    # licence, so the page gets its summary numbers and not its values.
    pd.DataFrame({"tid": both, "y2022": [fmt(sept.loc[t, HOURS]) for t in both]}).to_csv(OUT / "city_sept.csv", index=False)
    diff = (wz.loc[both] - sept.loc[both, HOURS]).stack()  # segment-hours present in both
    def side(tids):
        idx = diff.index.get_level_values(0).isin(tids)
        a, b = sept.loc[both, HOURS].stack().reindex(diff.index)[idx], wz.loc[both].stack().reindex(diff.index)[idx]
        return {"segments": int(len(set(diff.index.get_level_values(0)[idx]))), "y2022": round(float(a.mean()), 1),
                "y2025": round(float(b.mean()), 1), "change": round(float((b - a).mean()), 1)}
    waze_summary = {"metro": side(metro_tids), "rest": side(set(both) - metro_tids)}

# How much data the project rests on, counted from the downloads themselves.
def _lines(pattern):
    return sum(sum(1 for _ in open(f)) for f in sorted((ROOT / "data" / "raw").glob(pattern)))
raw_hourly = sorted((ROOT / "data" / "raw" / "bitcarrier_citywide_hourly").glob("*/*.jsonl"))
hourly = pd.concat((pd.read_json(f, lines=True)[["n_bins"]] for f in raw_hourly), ignore_index=True)
size = {
    "city_hourly_rows": int(len(hourly)), "city_readings": int(hourly["n_bins"].sum()),
    "city_days": len(raw_hourly), "city_months": len({f.parent.name for f in raw_hourly}),
    "city_segments": int(obs["tid"].nunique()),
    "caracas_rows": _lines("bitcarrier/*.jsonl"), "caracas_months": len(list((ROOT / "data" / "raw").glob("bitcarrier/*.jsonl"))),
    "cl134_rows": _lines("bitcarrier_cl134/*.jsonl"), "waze_rows": waze_rows,
}

p1 = pd.read_csv(ROOT / "dashboard" / "data" / "heldout_overall.csv").set_index("rung")
rt = pd.read_parquet(PROCESSED / "cl134_retest_scores.parquet")
rt = rt[(rt["scope"] == "06:00-20:00") & (rt["month"] == "all")].set_index("prediction")["mae"]
un = pd.read_parquet(PROCESSED / "cl134_unusual_scores.parquet")
un = un[un["decides"] & un["deciding"]]
cw = pd.read_parquet(PROCESSED / "citywide_scores.parquet")
cw = cw[(cw["decides"] == True) & (cw["scope"] == "All segments")]  # noqa: E712
cor = pd.read_parquet(PROCESSED / "citywide_corridors.parquet")
sc = pd.read_csv(ROOT / "scenario" / "metro_line1_scenario.csv")
chk = pd.read_parquet(PROCESSED / "metro_scenario_check.parquet")

r2 = lambda v: round(float(v), 2)  # noqa: E731
results = {
    "built": str(pd.Timestamp.now(tz="UTC").date()),
    "years": [{"year": y, "weekdays": n} for y, n in year_days.items()],
    "size": size,
    "waze": waze_summary,
    "phase1": {"naive_mae": r2(p1.loc["Naive profile", "mae"]), "model_mae": r2(p1.loc["Volume-delay", "mae"])},
    "cl134": {
        "retest": {"naive": r2(rt["Naive profile"]), "model": r2(rt["Simulation"]),
                   "ratio": round(float(rt["Simulation"] / rt["Naive profile"]), 3)},
        "unusual": [{"day": "2019-02-07", "what": "Car-free day", "naive": 7.53, "model": 4.58, "ratio": 0.61},
                    {"day": "2020-02-06", "what": "Car-free day", "naive": 5.02, "model": 5.02, "ratio": 1.00}]
        + [{"day": r.day, "what": r.case, "naive": r2(r.mae / r.ratio), "model": r2(r.mae), "ratio": r2(r.ratio)}
           for r in un.itertuples()],
    },
    "phase2": {
        "days": [{"day": r.day, "what": r.case, "deciding": bool(r.deciding), "segments": int(r.segments),
                  "naive": r2(r.mae / r.ratio), "model": r2(r.mae), "ratio": r2(r.ratio),
                  "median_pred": round(float(r.median_pred), 1), "median_obs": round(float(r.median_obs), 1)}
                 for r in cw.itertuples()],
        "corridors": [{"day": d, "corridors": int(len(g)), "better": int((g.ratio < 1).sum()),
                       "pass": int((g.ratio <= 0.8).sum())} for d, g in cor.groupby("day")],
    },
    "scenario": {
        "frozen": str(FROZEN),
        "segments_total": len(SEGMENTS), "segments_with_data": int(sc["tid"].nunique()),
        "levels": [{"key": k, "share_pct": int(s * 100), "multiplier": round(multiplier(s), 3)} for k, s in SHARES.items()],
        "periods": [{"hours": name, "base": r2(sc[sc.hour.isin(list(h))]["base_kmh"].mean()),
                     **{k: r2(sc[sc.hour.isin(list(h))][f"{k}_kmh"].mean()) for k in SHARES}}
                    for name, h in PEAKS.items()],
        "check": [{"day": r.day, "what": r.what, "multiplier": r.multiplier, "segments": int(r.segments),
                   "profile": round(float(r.profile_kmh), 1), "measured": round(float(r.measured_kmh), 1),
                   "model": round(float(r.model_kmh), 1), "ratio": r2(r.ratio)} for r in chk.itertuples()],
    },
}
(OUT / "results.json").write_text(json.dumps(results, indent=1))
print(json.dumps(results, indent=1)[:1500])
