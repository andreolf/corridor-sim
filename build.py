"""Build the data files the public site reads. Exploratory.

Copies the measured-speed tables and writes site/data/results.json from the
result files the pipeline produced. The page itself is site/index.html.

Run:  PYTHONPATH=src uv run python site/build.py
"""
import json
import shutil

import pandas as pd

from model.baseline import PROCESSED, ROOT
from model.metro_scenario import FROZEN, PEAKS, SEGMENTS, SHARES, multiplier

OUT = ROOT / "site" / "data"
OUT.mkdir(parents=True, exist_ok=True)
for name in ("city_segments.csv", "city_speeds.csv"):
    shutil.copy(ROOT / "dashboard" / "data" / name, OUT / name)
shutil.copy(ROOT / "scenario" / "metro_line1_scenario.csv", OUT / "metro_scenario.csv")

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
