"""Exploratory UXsim simulation of Calle 134 (KR7 to KR58, both directions).

Why this corridor: in the car-free-day screen (docs/car-free-day-screen.md)
Calle 134 was the corridor whose speeds rose most on 7 February 2019, so a
demand cut is visible in its data. Av. Caracas showed no such response.

What is simulated: twelve Bitcarrier segments as twelve UXsim links, six per
direction. Each link ends in a bottleneck. Part of the traffic drives the
whole corridor; the rest enters at one sensor node and leaves at the next.

Fixed from the training speeds, by rule (not tuned):
  free-flow speed per link   fastest hour between 06:00 and 20:00 in the
                             training profile (uncongested daytime speed)
  bottleneck per link        the discharge rate whose queue moves at the
                             slowest daytime hour of the training profile
Demand is estimated from the training speeds in two steps:
  1. outside the simulator, a volume-delay curve per link,
     speed = free / (1 + (s_link x d_direction(hour))^4), gives a load scale
     per link (12) and an hourly demand shape per direction (2 x 24, maximum
     1): 58 tuned values, as in rung 2;
  2. in the simulator each link is offered kappa x s x d of its bottleneck
     capacity, with one more tuned value, kappa, found by a line search.
Assumed: jam density 0.2 veh/m, one lane per link, reaction time 1 s, a
through-traffic share of 0.5, and demand above 1.05 x capacity is not loaded
(otherwise unserved trips pile up outside the model all day). There are no
counts on Calle 134 for these dates, so absolute vehicle numbers are nominal;
the speeds identify only the ratio of demand to capacity.

Train: normal weekdays of February (the car-free day excluded), per year.
Tests: normal weekdays of March 2019 (held out), and the car-free days
7 February 2019 and 6 February 2020 with demand multiplied by 0.74 during
the restriction hours, the multiplier fixed earlier in
docs/validation-plan.md (Amendment 1).

Everything here is exploratory. The free-flow rule was chosen after the 2019
car-free-day speeds on this corridor had been seen, so 2019 is not a clean
test. The same rule is also run with night speeds (00:00-05:00) as free flow
and reported next to it.

Run:  PYTHONPATH=src python src/model/uxsim_cl134.py
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares, minimize_scalar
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
RMAX = 1.05        # assumed ceiling on offered load / capacity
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
    mult = np.ones(24) if multiplier is None else np.asarray(multiplier, float)
    W = World(name="cl134", deltan=DELTAN, reaction_time=TAU, tmax=24 * 3600,
              print_mode=0, save_mode=0, show_mode=0, random_seed=SEED, cpp=True)
    for name, tids in DIRECTIONS.items():
        nodes = [f"{name}:{n}" for n in NODES[name]]
        y = 0 if name == "westbound" else 100
        for j, n in enumerate(nodes):
            W.addNode(n, j * 500, y)
            # A short exit link at every node, so that every vehicle leaving a
            # corridor link passes its bottleneck (UXsim removes a vehicle
            # whose destination is the link's end node before the bottleneck).
            W.addNode(f"{n}:out", j * 500, y + 30)
            W.addLink(f"exit:{n}", n, f"{n}:out", length=100, free_flow_speed=20,
                      jam_density=JAM, number_of_lanes=3)
        cap = np.array([params["capacity"][str(t)] for t in tids])
        scale = np.array([params["load"][str(t)] for t in tids]) * params["kappa"]
        for j, t in enumerate(tids):
            W.addLink(str(t), nodes[j], nodes[j + 1], length=float(lengths[t]),
                      free_flow_speed=params["free_flow"][str(t)] / 3.6,
                      jam_density=JAM, capacity_out=float(cap[j]))
        d = np.array(params["demand"][name])
        for h in range(24):
            # The cut applies to demand; the loading ceiling applies after it.
            load = cap * np.minimum(scale * d[h] * mult[h], RMAX)
            for o, dest, flow in od_flows(load):
                if flow > 1e-6:
                    W.adddemand(nodes[o], nodes[dest] + ":out", h * 3600, (h + 1) * 3600, flow)
    W.exec_simulation()
    # Speed as the sensors report it: link length over mean travel time.
    sim = pd.DataFrame(
        {h: {int(l.name): l.length / l.average_travel_time_between(h * 3600, (h + 1) * 3600) * 3.6
             for l in W.LINKS if l.name.isdigit()} for h in range(24)}).astype(float)
    sim.index.name, sim.columns.name = "tid", "hour"
    v = None
    if tracks:
        v = W.analyzer.vehicles_to_pandas()
        v = v[v.link.isin([l.name for l in W.LINKS if l.name.isdigit()])]
        v = v.assign(tid=v.link.astype(int))
    return sim, v


def queue_speed(cap: float, u: float) -> float:
    """Speed (m/s) inside a queue discharging at cap; u if cap is not binding."""
    k = JAM - cap / W_SPEED
    return min(u, cap / k)


def cap_for_speed(v: float) -> float:
    """Discharge rate (veh/s) whose queue moves at v m/s."""
    return v * JAM / (1 + v / W_SPEED)


def fixed_params(profile: pd.DataFrame, free: str = "day") -> dict:
    """Free-flow speed and bottleneck per link, read off the training profile."""
    slow = profile[DAY].min(axis=1)
    fast = profile[DAY].max(axis=1) if free == "day" else profile[[0, 1, 2, 3, 4]].median(axis=1)
    return {
        "free_flow": {str(t): float(fast[t]) for t in profile.index},
        "capacity": {str(t): float(cap_for_speed(min(slow[t], fast[t] * 0.95) / 3.6))
                     for t in profile.index},
    }


def demand_from_speeds(profile: pd.DataFrame, free_flow: dict) -> tuple[dict, dict]:
    """Step 1: load scale per link and hourly demand shape per direction."""
    load, demand = {}, {}
    for name, tids in DIRECTIONS.items():
        vf = np.array([free_flow[str(t)] for t in tids])[:, None]
        obs = np.minimum(profile.loc[tids, range(24)].to_numpy(), vf)

        def resid(p):
            s, d = p[:6, None], p[None, 6:]
            return (vf / (1 + (s * d) ** EXPONENT) - obs).ravel()

        r = least_squares(resid, np.r_[np.ones(6), np.full(24, 0.7)], bounds=(0.0, 5.0))
        s, d = r.x[:6], r.x[6:]
        for t, v in zip(tids, s * d.max()):
            load[str(t)] = float(v)
        demand[name] = (d / d.max()).tolist()
    return load, demand


def fit(profile: pd.DataFrame, lengths: dict, free: str = "day") -> tuple[dict, list]:
    params = fixed_params(profile, free)
    params["load"], params["demand"] = demand_from_speeds(profile, params["free_flow"])
    target = profile.clip(upper=pd.Series({t: params["free_flow"][str(t)] for t in profile.index}),
                          axis=0)
    history = []

    def loss(kappa: float) -> float:
        sim, _ = simulate({**params, "kappa": float(kappa)}, lengths)
        mae = float((sim - target)[DAY].abs().stack().mean())
        history.append((round(float(kappa), 4), round(mae, 3)))
        print(f"  kappa {kappa:.3f}: MAE {mae:.2f} km/h", flush=True)
        return mae

    # Step 2. The loss is not smooth (queues switch on and off), so scan first.
    grid = np.arange(0.7, 1.51, 0.1)
    k0 = float(grid[int(np.argmin([loss(k) for k in grid]))])
    r = minimize_scalar(loss, bounds=(k0 - 0.1, k0 + 0.1), method="bounded",
                        options={"maxiter": 6, "xatol": 0.005})
    params["kappa"] = min(history, key=lambda x: x[1])[0]
    return params, history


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
    params, history = fit(profile, lengths, free)
    sim_normal, tr_normal = simulate(params, lengths, tracks=tracks)
    mult = np.ones(24)
    mult[list(hours)] = MULTIPLIER
    sim_cf, tr_cf = simulate(params, lengths, multiplier=mult, tracks=tracks)

    sets = [(f"Normal weekdays, {month.replace('_', ' ')} (training)", train, False)]
    if day.year == 2019:
        sets.append(("Normal weekdays, Marzo 2019 (held out)",
                     normal_weekdays(load_month("Marzo_2019")), False))
    sets.append((f"Car-free day {day}", carfree, True))
    rows = []
    for label, days, is_cf in sets:
        preds = [("Naive profile", profile), ("Simulation, demand unchanged", sim_normal)]
        if is_cf:
            preds.append((f"Simulation, demand x {MULTIPLIER}", sim_cf))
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
    return {"params": params, "history": history, "rows": rows, "hourly": hourly,
            "tracks": {"normal": tr_normal, "carfree": tr_cf}}


def main() -> None:
    PROC.mkdir(parents=True, exist_ok=True)
    cases = {(str(d), "day"): run_case(d, "day", tracks=d.year == 2019) for d in CAR_FREE}
    cases[("2019-02-07", "night")] = run_case(dt.date(2019, 2, 7), "night")

    rows = [r for c in cases.values() for r in c["rows"]]
    pd.DataFrame(rows).to_parquet(PROC / "uxsim_cl134_scores.parquet")
    (PROC / "uxsim_cl134_params.json").write_text(json.dumps(
        {f"{k[0]}|{k[1]}": {"params": c["params"], "kappa_search": c["history"]}
         for k, c in cases.items()}, indent=1))
    pd.DataFrame([h for k, c in cases.items() if k[1] == "day" for h in c["hourly"]]
                 ).to_parquet(PROC / "uxsim_cl134_hourly.parquet")
    for label, tr in cases[("2019-02-07", "day")]["tracks"].items():
        tr[["name", "t", "tid", "x", "v"]].to_parquet(PROC / f"uxsim_cl134_tracks_{label}.parquet")

    lines = [
        "# Calle 134 simulation: exploratory results", "",
        "Produced by `src/model/uxsim_cl134.py`; the model and its assumptions are",
        "described at the top of that file. Exploratory: the free-flow rule was",
        "chosen after the 2019 car-free-day speeds on this corridor had been seen.", "",
        "Scores are for 06:00 to 20:00, all twelve segments, hourly speeds."]
    for (day, free), c in cases.items():
        lines += ["", f"## Trained on February {day[:4]}, free-flow speed from "
                  + ("the fastest daytime hour" if free == "day" else "night speeds (00:00-05:00)"), "",
                  f"kappa = {c['params']['kappa']:.3f}; MAE against the training profile "
                  f"{min(h[1] for h in c['history']):.2f} km/h.", "",
                  "| Days | Days (n) | Prediction | MAE km/h | MAPE % | Median predicted | Median measured |",
                  "|---|---|---|---|---|---|---|"]
        for r in c["rows"]:
            lines.append(f"| {r['days']} | {r['n_days']} | {r['prediction']} | {r['mae']:.2f} | "
                         f"{r['mape_pct']:.1f} | {r['median_pred']:.1f} | {r['median_obs']:.1f} |")
    (DOCS / "cl134-simulation.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
