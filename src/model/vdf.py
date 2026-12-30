"""Rung 2: per-segment volume-delay curve with demand fitted from speeds.

Exploratory. Defined in docs/validation-plan.md:

    speed(segment, t) = v0(segment) / (1 + (s(segment) * d(direction, hour(t)))**4)

- v0: free-flow speed, the median training speed 00:00-05:00. Fixed, not tuned.
- exponent 4: fixed, not tuned.
- d: hourly demand ratio per direction (2 x 24), with d = 1 at 18:00 in each
  direction (the normalisation). 46 free numbers.
- s: load scale per segment. 12 free numbers. Total tuned: 58.

"Demand" here is a load ratio, not vehicles per hour.

The fit targets the training-days median profile (rung 1), by least squares
on speed. `python src/model/vdf.py` fits on the training period only and
never reads a held-out day.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from model.baseline import PROCESSED, STRETCH, STRETCH_TIDS, weekday_profile

# Split fixed in docs/validation-plan.md.
TRAIN_START, TRAIN_END = dt.date(2019, 2, 1), dt.date(2019, 7, 31)

EXPONENT = 4.0
REF_HOUR = 18  # d is fixed to 1 here, per direction
DIRECTION = {t: d for d, segs in STRETCH.items() for t, _, _ in segs}
N_TUNED = 58


def free_flow(obs: pd.DataFrame) -> pd.Series:
    """Median weekday speed 00:00-05:00 per segment."""
    night = obs[(obs["day_type"] == "weekday") & (obs["tod_min"] < 300)]
    return night.groupby("tid")["speed_kmh"].median()


def _unpack(theta, tids, dirs):
    """theta -> (s per tid, d[direction][hour]). Parameters are logs."""
    n = len(tids)
    s = dict(zip(tids, np.exp(theta[:n])))
    d, k = {}, n
    for direction in dirs:
        hours = np.ones(24)
        free = [h for h in range(24) if h != REF_HOUR]
        hours[free] = np.exp(theta[k:k + 23])
        d[direction] = hours
        k += 23
    return s, d


def _speed(v0, s, d_hour):
    return v0 / (1.0 + (s * d_hour) ** EXPONENT)


def fit(profile: pd.DataFrame, v0: pd.Series) -> dict:
    """Fit s and d to a median profile (columns tid, tod_min, speed_median)."""
    p = profile[["tid", "tod_min", "speed_median"]].copy()
    p["direction"] = p["tid"].map(DIRECTION)
    p["hour"] = p["tod_min"] // 60
    tids = sorted(p["tid"].unique())
    dirs = sorted(p["direction"].unique())
    tid_idx = p["tid"].map({t: i for i, t in enumerate(tids)}).to_numpy()
    dir_of = p["direction"].to_numpy()
    hour = p["hour"].to_numpy()
    v0_row = p["tid"].map(v0).to_numpy()
    y = p["speed_median"].to_numpy()

    def predict(theta):
        s, d = _unpack(theta, tids, dirs)
        s_row = np.array([s[t] for t in tids])[tid_idx]
        d_row = np.array([d[a][h] for a, h in zip(dir_of, hour)])
        return _speed(v0_row, s_row, d_row)

    # Deterministic start: load ratio implied by each median, averaged.
    x = np.clip(v0_row / y - 1.0, 1e-4, None) ** (1 / EXPONENT)
    p["x"] = x
    ref = p[p["hour"] == REF_HOUR].groupby("tid")["x"].mean()
    s0 = np.array([ref[t] for t in tids])
    theta0 = [np.log(s0)]
    for a in dirs:
        g = p[p["direction"] == a]
        ratio = (g["x"] / g["tid"].map(ref)).groupby(g["hour"]).mean()
        theta0.append(np.log([ratio[h] for h in range(24) if h != REF_HOUR]))
    theta0 = np.concatenate(theta0)
    assert len(theta0) == N_TUNED or len(tids) != 12

    res = least_squares(lambda th: predict(th) - y, theta0, method="trf")
    s, d = _unpack(res.x, tids, dirs)
    return {
        "exponent": EXPONENT,
        "ref_hour": REF_HOUR,
        "n_tuned": int(len(res.x)),
        "converged": bool(res.success),
        "rmse_on_profile_kmh": float(np.sqrt(np.mean(res.fun ** 2))),
        "v0_kmh": {int(t): float(v0[t]) for t in tids},
        "s": {int(t): float(s[t]) for t in tids},
        "d": {a: [float(v) for v in d[a]] for a in dirs},
    }


def predict(params: dict, demand_multiplier=1.0) -> pd.DataFrame:
    """Predicted speed for every segment and 15-minute bin.

    `demand_multiplier` scales d on a perturbed day: one number, or 24
    hourly values. It must come from the validation plan's Amendments, never
    from that day's speeds.
    """
    rows = []
    for tid, s in params["s"].items():
        tid = int(tid)
        v0 = params["v0_kmh"][tid] if tid in params["v0_kmh"] else params["v0_kmh"][str(tid)]
        d = np.asarray(params["d"][DIRECTION[tid]]) * np.asarray(demand_multiplier, dtype=float)
        for tod in range(0, 1440, 15):
            rows.append((tid, tod, _speed(v0, s, d[tod // 60])))
    return pd.DataFrame(rows, columns=["tid", "tod_min", "speed_pred"])


def score(obs: pd.DataFrame, pred: pd.DataFrame) -> pd.DataFrame:
    """Join observations to predictions and add absolute / percentage error.

    Observations with no prediction are dropped and counted by the caller;
    nothing is filled.
    """
    e = obs.merge(pred, on=["tid", "tod_min"], how="inner")
    e["abs_err"] = (e["speed_pred"] - e["speed_kmh"]).abs()
    e["pct_err"] = e["abs_err"] / e["speed_kmh"]
    return e


def summary(e: pd.DataFrame) -> dict:
    day = e[(e["tod_min"] >= 360) & (e["tod_min"] < 1200)]
    return {
        "n": int(len(e)),
        "mae": float(e["abs_err"].mean()),
        "mape": float(e["pct_err"].mean()),
        "mae_06_20": float(day["abs_err"].mean()),
        "mape_06_20": float(day["pct_err"].mean()),
    }


def fit_on(obs: pd.DataFrame, dates) -> tuple[dict, pd.DataFrame]:
    """Fit rung 2 on the given days. Returns (params, naive profile)."""
    dates = set(dates)
    sub = obs[obs["date"].isin(dates)]
    prof = weekday_profile(sub)
    return fit(prof, free_flow(sub)), prof


def load_training() -> pd.DataFrame:
    """Normal weekdays on the stretch, training period only."""
    obs = pd.read_parquet(PROCESSED / "bitcarrier_caracas_2019.parquet")
    obs = obs[obs["tid"].isin(STRETCH_TIDS) & (obs["day_type"] == "weekday")]
    return obs[(obs["date"] >= TRAIN_START) & (obs["date"] <= TRAIN_END)]


def _line(label, e_naive, e_vdf):
    a, b = summary(e_naive), summary(e_vdf)
    print(f"{label}: n={a['n']:,}")
    for name, r in (("naive profile", a), ("volume-delay", b)):
        print(f"  {name:14s} MAE {r['mae']:.2f} km/h  MAPE {100 * r['mape']:.1f}%  |  "
              f"06-20h MAE {r['mae_06_20']:.2f}  MAPE {100 * r['mape_06_20']:.1f}%")
    print(f"  ratio of MAE, volume-delay / naive: {b['mae'] / a['mae']:.3f}")


def main() -> None:
    train = load_training()
    days = sorted(train["date"].unique())
    print(f"training weekdays: {len(days)} ({days[0]} to {days[-1]})")

    # Check inside the training period: fit Feb-May, score Jun-Jul.
    early = [d for d in days if d.month <= 5]
    late = train[train["date"].isin([d for d in days if d.month >= 6])]
    p_in, prof_in = fit_on(train, early)
    naive_in = prof_in.rename(columns={"speed_median": "speed_pred"})[["tid", "tod_min", "speed_pred"]]
    _line("fit Feb-May, scored on Jun-Jul (inside training)", score(late, naive_in), score(late, predict(p_in)))

    # The fit that will be scored on held-out days.
    params, prof = fit_on(train, days)
    naive = prof.rename(columns={"speed_median": "speed_pred"})[["tid", "tod_min", "speed_pred"]]
    _line("fit Feb-Jul, scored on Feb-Jul (in sample)", score(train, naive), score(train, predict(params)))
    print(f"tuned parameters: {params['n_tuned']}; converged: {params['converged']}; "
          f"RMSE against the median profile: {params['rmse_on_profile_kmh']:.2f} km/h")

    params["train_start"], params["train_end"] = str(TRAIN_START), str(TRAIN_END)
    params["train_weekdays"] = len(days)
    (PROCESSED / "vdf_params.json").write_text(json.dumps(params, indent=1))
    naive.rename(columns={"speed_pred": "speed_naive"}).merge(
        predict(params).rename(columns={"speed_pred": "speed_vdf"}), on=["tid", "tod_min"]
    ).to_parquet(PROCESSED / "train_fit_predictions.parquet", index=False)


if __name__ == "__main__":
    main()
