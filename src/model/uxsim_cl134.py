"""Exploratory UXsim simulation of Calle 134 (KR7 to KR58, both directions).

Why this corridor: in the car-free-day screen (docs/car-free-day-screen.md)
Calle 134 was the corridor whose speeds rose most on 7 February 2019, so a
demand cut is visible in its data. Av. Caracas showed no such response.

The model has two parts.

1. A volume-delay curve per link, fitted outside the simulator:
       speed = free / (1 + x^4),   x = demand over capacity of that link.
   Each direction has RANK = 2 hourly demand patterns (each with maximum 1)
   and each link a weight on each pattern: 2 x (6 x 2 + 2 x 24) = 120 fitted
   values, 112 of them independent. The free-flow speed of a link is set by
   rule, not fitted: the fastest hour between 06:00 and 20:00 in the training
   profile. With one pattern per direction (the first version of this file)
   every link in a direction had to peak at the same hours, which the speeds
   contradict. The number of patterns was chosen by leaving days out inside
   February (see rank_check); the result is in docs/cl134-simulation.md.

2. UXsim moves vehicles over twelve links, six per direction. At the start of
   every hour each link's running speed is set to the curve's speed for that
   hour. Part of the traffic drives the whole corridor; the rest enters at one
   sensor node and leaves at the next.

What the simulator does not add: its speeds are the curve's speeds, so every
prediction, including the response to a demand cut, comes from the curve.
The first version of this file let UXsim produce the delay itself, with a
bottleneck at the end of every link. That scored 6.20 km/h on held-out normal
days against 2.41 for the naive profile, for a structural reason: a
bottleneck queue is empty below capacity and grows without limit above it,
while the measured speeds fall gradually as load rises (signals and side
friction, which are not public and not modelled). The bottlenecks were
removed.

Assumed: jam density 0.2 veh/m, one lane per link, reaction time 1 s, a
through-traffic share of 0.5, and a nominal 0.25 veh/s per link at x = 1.
There are no counts on Calle 134 for these dates, so vehicle numbers are
nominal; the speeds identify only the ratio of demand to capacity.

Train: normal weekdays of February (the car-free day excluded), per year.
Tests: normal weekdays of March 2019 (held out), and the car-free days
7 February 2019 and 6 February 2020 with demand multiplied by 0.74 during
the restriction hours, the multiplier fixed earlier in
docs/validation-plan.md (Amendment 1).

Everything here is exploratory. The free-flow rule was chosen after the 2019
car-free-day speeds on this corridor had been seen, and the two-pattern curve
was chosen after the March 2019 scores of the first version had been seen, so
neither 2019 test is clean. The same model is also run with night speeds
(00:00-05:00) as free flow and reported next to it.

Run:  PYTHONPATH=src python src/model/uxsim_cl134.py
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from uxsim import World

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bitcarrier_cl134"
PROC = ROOT / "data" / "processed"
DOCS = ROOT / "docs"

# Segment order along each direction of travel.
WEST = [1000196, 1000195, 1000229, 1000233, 1000235, 1000237]  # KR7 -> KR58
EAST = [1000238, 1000236, 1000194, 1000234, 1000230, 1000197]  # KR58 -> KR7
DIRECTIONS = {"westbound": WEST, "eastbound": EAST}
NODES = {"westbound": ["KR7", "KR9", "KR10", "KR15", "KR19", "KR53", "KR58"],
         "eastbound": ["KR58", "KR53", "KR19", "KR15", "KR10", "KR9", "KR7"]}

HOLIDAYS = {dt.date(2019, 3, 25)}
# car-free day -> (training month file, restriction hours)
CAR_FREE = {dt.date(2019, 2, 7): ("Febrero_2019", range(5, 19)),
            dt.date(2020, 2, 6): ("Febrero_2020", range(5, 20))}
MULTIPLIER = 0.74
THROUGH = 0.5      # assumed share of the lightest link's load that drives end to end
DAY = list(range(6, 20))

JAM = 0.2          # veh/m, assumed
TAU = 1.0          # s, UXsim reaction time
W_SPEED = 1 / (TAU * JAM)   # backward wave speed, m/s
DELTAN = 5
RANK = 2           # hourly demand patterns per direction
NOMINAL_FLOW = 0.25  # veh/s on a link at demand = capacity; nominal, no counts
FREE_LOAD = 0.9    # volumes stay below this share of what a link can carry
EXPONENT = 4.0
SEED = 0


# ---------------------------------------------------------------- data

def load_month(name: str) -> pd.DataFrame:
    df = pd.read_json(RAW / f"Velocidades_Bitcarrier_{name}.jsonl", lines=True)
    df = df[(df.TYPE == 1) & df.VEL_PROMEDIO.notna() & (df.VEL_PROMEDIO > 0)].copy()
    df["ts"] = pd.to_datetime(df.INICIO, unit="ms")
    df = df.drop_duplicates(["TID", "ts"])
    df["date"] = df.ts.dt.date
    df["hour"] = df.ts.dt.hour
    return df[["TID", "ts", "date", "hour", "VEL_PROMEDIO", "DISTANCE"]].rename(
        columns={"TID": "tid", "VEL_PROMEDIO": "speed", "DISTANCE": "length"})


def normal_weekdays(df: pd.DataFrame) -> pd.DataFrame:
    d = pd.to_datetime(df.date)
    keep = (d.dt.day_of_week < 5) & ~df.date.isin(HOLIDAYS | set(CAR_FREE))
    return df[keep]


def hourly_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Median over days of the hourly mean speed, per segment."""
    day = df.groupby(["tid", "date", "hour"]).speed.mean().reset_index()
    return day.groupby(["tid", "hour"]).speed.median().unstack("hour")


# ---------------------------------------------------------------- model

def cap_for_speed(v: float) -> float:
    """Largest flow (veh/s) a link can carry at running speed v m/s."""
    return v * JAM / (1 + v / W_SPEED)


def free_flow_speeds(profile: pd.DataFrame, free: str = "day") -> dict:
    """Free-flow speed per link (km/h), read off the training profile by rule."""
    fast = profile[DAY].max(axis=1) if free == "day" else profile[[0, 1, 2, 3, 4]].median(axis=1)
    return {str(t): float(fast[t]) for t in profile.index}


def demand_from_speeds(profile: pd.DataFrame, free_flow: dict, rank: int = RANK) -> tuple[dict, dict]:
    """Volume-delay fit: `rank` hourly demand patterns per direction and, per
    link, one weight on each pattern. No simulator is involved."""
    load, demand = {}, {}
    for name, tids in DIRECTIONS.items():
        vf = np.array([free_flow[str(t)] for t in tids])[:, None]
        obs = np.minimum(profile.loc[tids, range(24)].to_numpy(), vf)

        def resid(p):
            s, d = p[:6 * rank].reshape(6, rank), p[6 * rank:].reshape(rank, 24)
            return (vf / (1 + (s @ d) ** EXPONENT) - obs).ravel()

        # A fixed, slightly uneven start so that the patterns can separate.
        s0 = 1.0 / rank + 0.2 * np.random.default_rng(SEED).random(6 * rank) * (rank > 1)
        r = least_squares(resid, np.r_[s0, np.full(24 * rank, 0.7)], bounds=(0.0, 5.0))
        s, d = r.x[:6 * rank].reshape(6, rank), r.x[6 * rank:].reshape(rank, 24)
        peak = np.maximum(d.max(axis=1), 1e-9)          # each pattern has maximum 1
        for t, row in zip(tids, s * peak):
            load[str(t)] = row.tolist()
        demand[name] = (d / peak[:, None]).tolist()
    return load, demand


def fit(profile: pd.DataFrame, free: str = "day", rank: int = RANK) -> dict:
    params = {"free_flow": free_flow_speeds(profile, free)}
    params["load"], params["demand"] = demand_from_speeds(profile, params["free_flow"], rank)
    return params


def saturation(params: dict, name: str, multiplier=None) -> np.ndarray:
    """Demand over capacity per link and hour (6 x 24) for one direction."""
    mult = np.ones(24) if multiplier is None else np.asarray(multiplier, float)
    s = np.array([params["load"][str(t)] for t in DIRECTIONS[name]])
    return s @ (np.array(params["demand"][name]) * mult)


def curve_speed(params: dict, multiplier=None) -> pd.DataFrame:
    """Hourly speed per segment (km/h) from the volume-delay curve."""
    out = {}
    for name, tids in DIRECTIONS.items():
        for t, x in zip(tids, saturation(params, name, multiplier)):
            out[t] = params["free_flow"][str(t)] / (1 + x ** EXPONENT)
    p = pd.DataFrame(out).T
    p.index.name, p.columns.name = "tid", "hour"
    return p


def od_flows(load: np.ndarray) -> list[tuple[int, int, float]]:
    """Trips that offer load[i] to link i.

    A through flow of THROUGH x the lightest load runs end to end; the rest of
    each link's load enters at its start node and leaves at its end node.
    """
    through = THROUGH * float(load.min())
    out = [(0, len(load), through)]
    out += [(i, i + 1, float(c) - through) for i, c in enumerate(load)]
    return out


def simulate(params: dict, lengths: dict, multiplier=None, tracks: bool = False):
    """Run one day. Returns hourly speed per segment (km/h) and the vehicle log."""
    speed = curve_speed(params, multiplier) / 3.6          # m/s, tid x hour
    W = World(name="cl134", deltan=DELTAN, reaction_time=TAU, tmax=24 * 3600,
              print_mode=0, save_mode=0, show_mode=0, random_seed=SEED, cpp=True)
    links = {}
    for name, tids in DIRECTIONS.items():
        nodes = [f"{name}:{n}" for n in NODES[name]]
        for j, n in enumerate(nodes):
            W.addNode(n, j * 500, 0 if name == "westbound" else 100)
        for j, t in enumerate(tids):
            links[t] = W.addLink(str(t), nodes[j], nodes[j + 1], length=float(lengths[t]),
                                 free_flow_speed=float(speed.loc[t, 0]), jam_density=JAM)
        x = saturation(params, name, multiplier)
        for h in range(24):
            # Nominal volumes, kept below what the link can carry at this speed.
            room = np.array([cap_for_speed(speed.loc[t, h]) for t in tids])
            load = np.minimum(NOMINAL_FLOW * np.minimum(x[:, h], 1.0), FREE_LOAD * room)
            for o, dest, flow in od_flows(load):
                if flow > 1e-6:
                    W.adddemand(nodes[o], nodes[dest], h * 3600, (h + 1) * 3600, flow)
    for h in range(24):
        for t, link in links.items():
            link.change_free_flow_speed(float(speed.loc[t, h]))
        W.exec_simulation(until_t=(h + 1) * 3600)
    # Speed as the sensors report it: link length over mean travel time.
    sim = pd.DataFrame(
        {h: {int(l.name): l.length / l.average_travel_time_between(h * 3600, (h + 1) * 3600) * 3.6
             for l in W.LINKS} for h in range(24)}).astype(float)
    sim.index.name, sim.columns.name = "tid", "hour"
    v = None
    if tracks:
        v = W.analyzer.vehicles_to_pandas()
        v = v[v.link.isin([l.name for l in W.LINKS])]
        v = v.assign(tid=v.link.astype(int))
    return sim, v


def rank_check(train: pd.DataFrame, ranks=(1, 2, 3), folds: int = 4) -> list[dict]:
    """Leave-days-out error of the curve inside the training month, per number
    of demand patterns, next to the naive profile on the same days."""
    dates = sorted(train.date.unique())
    rows = []
    for rank in ranks:
        mae, naive = [], []
        for f in range(folds):
            out = train.date.isin(dates[f::folds])
            profile = hourly_profile(train[~out])
            mae.append(score(curve_speed(fit(profile, rank=rank)), train[out])["mae"])
            naive.append(score(profile, train[out])["mae"])
        rows.append({"patterns": rank, "fitted_values": 2 * (6 * rank + 24 * rank),
                     "mae": float(np.mean(mae)), "naive_mae": float(np.mean(naive))})
    return rows


# ---------------------------------------------------------------- scoring

def score(pred: pd.DataFrame, obs_days: pd.DataFrame, hours=range(6, 20)) -> dict:
    """MAE and MAPE of an hourly prediction against hourly day observations."""
    o = obs_days.groupby(["tid", "date", "hour"]).speed.mean().reset_index()
    o = o[o.hour.isin(hours)]
    p = pred.stack().rename("pred").reset_index()
    p.columns = ["tid", "hour", "pred"]
    m = o.merge(p, on=["tid", "hour"]).dropna()
    e = (m.pred - m.speed).abs()
    return {"mae": float(e.mean()), "mape_pct": float((e / m.speed).mean() * 100),
            "n": int(len(m)), "median_pred": float(m.pred.median()),
            "median_obs": float(m.speed.median())}


def run_case(day: dt.date, free: str = "day", tracks: bool = False) -> dict:
    month, hours = CAR_FREE[day]
    df = load_month(month)
    lengths = df.groupby("tid").length.first().to_dict()
    train = normal_weekdays(df)
    carfree = df[df.date == day]
    profile = hourly_profile(train)
    print(f"case {day}, free flow: {free}", flush=True)
    params = fit(profile, free)
    mult = np.ones(24)
    mult[list(hours)] = MULTIPLIER
    curve_normal, curve_cf = curve_speed(params), curve_speed(params, mult)
    sim_normal, tr_normal = simulate(params, lengths, tracks=tracks)
    sim_cf, tr_cf = simulate(params, lengths, multiplier=mult, tracks=tracks)
    gap = float((sim_normal - curve_normal)[DAY].abs().stack().mean())

    sets = [(f"Normal weekdays, {month.replace('_', ' ')} (training)", train, False)]
    if day.year == 2019:
        sets.append(("Normal weekdays, Marzo 2019 (held out)",
                     normal_weekdays(load_month("Marzo_2019")), False))
    sets.append((f"Car-free day {day}", carfree, True))
    rows = []
    for label, days, is_cf in sets:
        preds = [("Naive profile", profile), ("Curve alone, demand unchanged", curve_normal),
                 ("Simulation, demand unchanged", sim_normal)]
        if is_cf:
            preds += [(f"Curve alone, demand x {MULTIPLIER}", curve_cf),
                      (f"Simulation, demand x {MULTIPLIER}", sim_cf)]
        for pname, p in preds:
            rows.append({"case": str(day), "free_flow": free, "days": label,
                         "n_days": int(days.date.nunique()), "prediction": pname,
                         **score(p, days)})
    hourly = []
    for name, tids in DIRECTIONS.items():
        for k, t in enumerate(tids):
            for h in range(24):
                cf = carfree[(carfree.tid == t) & (carfree.hour == h)].speed
                hourly.append({
                    "case": str(day), "direction": name, "seg_order": k, "tid": t, "hour": h,
                    "segment": f"{NODES[name][k]} to {NODES[name][k + 1]}",
                    "length_m": lengths[t],
                    "measured_normal": profile.loc[t, h], "sim_normal": sim_normal.loc[t, h],
                    "measured_carfree": cf.mean() if len(cf) else np.nan,
                    "sim_carfree": sim_cf.loc[t, h]})
    return {"params": params, "gap": gap, "rows": rows, "hourly": hourly,
            "rank_check": rank_check(train) if free == "day" else None,
            "tracks": {"normal": tr_normal, "carfree": tr_cf}}


def main() -> None:
    PROC.mkdir(parents=True, exist_ok=True)
    cases = {(str(d), "day"): run_case(d, "day", tracks=d.year == 2019) for d in CAR_FREE}
    cases[("2019-02-07", "night")] = run_case(dt.date(2019, 2, 7), "night")

    rows = [r for c in cases.values() for r in c["rows"]]
    pd.DataFrame(rows).to_parquet(PROC / "uxsim_cl134_scores.parquet")
    (PROC / "uxsim_cl134_params.json").write_text(json.dumps(
        {f"{k[0]}|{k[1]}": {"params": c["params"], "rank_check": c["rank_check"]}
         for k, c in cases.items()}, indent=1))
    pd.DataFrame([h for k, c in cases.items() if k[1] == "day" for h in c["hourly"]]
                 ).to_parquet(PROC / "uxsim_cl134_hourly.parquet")
    for label, tr in cases[("2019-02-07", "day")]["tracks"].items():
        tr[["name", "t", "tid", "x", "v"]].to_parquet(PROC / f"uxsim_cl134_tracks_{label}.parquet")

    lines = [
        "# Calle 134 simulation: exploratory results", "",
        "Produced by `src/model/uxsim_cl134.py`; the model and its assumptions are",
        "described at the top of that file. Exploratory: the free-flow rule was",
        "chosen after the 2019 car-free-day speeds on this corridor had been seen,",
        "and the two-pattern curve after the March 2019 scores of the first version.", "",
        "Scores are for 06:00 to 20:00, all twelve segments, hourly speeds.",
        "\"Curve alone\" is the volume-delay curve without the simulator; the",
        "simulator takes its link speeds from that curve, so the two differ only",
        "by vehicles that are on a link when the hour changes."]
    for (day, free), c in cases.items():
        lines += ["", f"## Trained on February {day[:4]}, free-flow speed from "
                  + ("the fastest daytime hour" if free == "day" else "night speeds (00:00-05:00)"), "",
                  f"Mean gap between simulation and curve, 06:00 to 20:00: {c['gap']:.2f} km/h.", "",
                  "| Days | Days (n) | Prediction | MAE km/h | MAPE % | Median predicted | Median measured |",
                  "|---|---|---|---|---|---|---|"]
        for r in c["rows"]:
            lines.append(f"| {r['days']} | {r['n_days']} | {r['prediction']} | {r['mae']:.2f} | "
                         f"{r['mape_pct']:.1f} | {r['median_pred']:.1f} | {r['median_obs']:.1f} |")
        if c["rank_check"]:
            lines += ["", "Number of demand patterns per direction, checked by leaving days out "
                      f"inside February {day[:4]} (four folds):", "",
                      "| Patterns | Fitted values | Curve MAE km/h | Naive MAE km/h |", "|---|---|---|---|"]
            lines += [f"| {r['patterns']} | {r['fitted_values']} | {r['mae']:.2f} | {r['naive_mae']:.2f} |"
                      for r in c["rank_check"]]
    (DOCS / "cl134-simulation.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
