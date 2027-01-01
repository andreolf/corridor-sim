"""Unusual-day test of the Calle 134 model.

The days, demand multipliers, training days and pass marks are in
docs/cl134-unusual-days-plan.md, written before these months were downloaded.
Nothing is fitted to a test day.

Run:  PYTHONPATH=src python src/model/cl134_unusual.py
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from model import uxsim_cl134 as m

PASS_RATIO = 0.80
MIN_TRAIN_DAYS = 5
MIN_SEGMENT_HOURS = 84   # half of 12 segments x 14 daytime hours
# Car-free days already scored in docs/cl134-simulation.md: simulation / naive.
EARLIER = {"2019-02-07": 0.61, "2020-02-06": 1.00}


def d(y: int, mo: int, day: int) -> dt.date:
    return dt.date(y, mo, day)


MARCH_TRAIN = [d(2020, 3, x) for x in range(2, 14)]
SEPT_TRAIN = [d(2022, 9, x) for x in range(1, 31) if x != 22]
CASES = [
    # label, file, test day, training days, restricted hours, multipliers (first decides), deciding
    ("Stay-at-home drill", "Marzo_2020", d(2020, 3, 20), MARCH_TRAIN, range(6, 24), (0.15,), True),
    ("Car-free day", "Septiembre_2022", d(2022, 9, 22), SEPT_TRAIN, range(5, 21), (0.74, 0.55), True),
] + [("National quarantine", "Marzo_2020", d(2020, 3, x), MARCH_TRAIN, range(24), (0.15,), False)
     for x in (24, 25, 26, 27, 30, 31)]


def verdict(mae: float, naive_mae: float) -> str:
    return "Pass" if mae <= PASS_RATIO * naive_mae else "Fail"


def overall(ratios: list[float]) -> str:
    passes = sum(r <= PASS_RATIO for r in ratios)
    n = len(ratios)
    if passes >= 0.75 * n:
        return f"{passes} of {n} pass: the model responds to demand changes on this street"
    if passes > 0.25 * n:
        return f"{passes} of {n} pass: mixed; not shown"
    return f"{passes} of {n} pass: the model does not respond to demand changes on this street"


def weekdays(df: pd.DataFrame, days: list[dt.date]) -> pd.DataFrame:
    df = df[df.date.isin(days)]
    return df[pd.to_datetime(df.date).dt.day_of_week < 5]


def main() -> None:
    fitted: dict = {}
    rows, notes = [], []
    for label, month, day, train_days, hours, multipliers, deciding in CASES:
        df = m.load_month(month)
        df = df[df.tid.isin(m.WEST + m.EAST)]
        train, test = weekdays(df, train_days), df[df.date == day]
        n_train = int(train.date.nunique())
        n_test = int(test[test.hour.isin(m.DAY)].groupby(["tid", "hour"]).ngroups)
        base = {"case": label, "day": str(day), "deciding": deciding, "n_train_days": n_train}
        if n_train < MIN_TRAIN_DAYS or n_test < MIN_SEGMENT_HOURS:
            notes.append(f"{day}: missing data ({n_train} training days, {n_test} daytime segment-hours)")
            continue
        if month not in fitted:
            profile = m.hourly_profile(train)
            lengths = df.groupby("tid").length.first().to_dict()
            fitted[month] = (profile, lengths, {f: m.fit(profile, f) for f in ("day", "night")}, {})
        profile, lengths, params, sims = fitted[month]
        preds = [("Naive profile", profile, False)]
        for mult_value in (None,) + tuple(multipliers):
            mult = None
            if mult_value is not None:
                mult = np.ones(24)
                mult[list(hours)] = mult_value
            tag = "demand unchanged" if mult_value is None else f"demand x {mult_value}"
            key = (mult_value, tuple(hours))
            if key not in sims:
                print(f"simulating {month}, {tag}", flush=True)
                sims[key] = m.simulate(params["day"], lengths, multiplier=mult)[0]
            preds.append((f"Curve alone, {tag}", m.curve_speed(params["day"], mult), False))
            preds.append((f"Simulation, {tag}", sims[key], mult_value == multipliers[0]))
            if mult_value == multipliers[0]:
                preds.append((f"Curve alone, night free-flow, {tag}",
                              m.curve_speed(params["night"], mult), False))
        naive = m.score(profile, test)
        for name, p, decides in preds:
            s = m.score(p, test)
            rows.append({**base, "prediction": name, "decides": decides,
                         "ratio": s["mae"] / naive["mae"], **s})

    out = pd.DataFrame(rows)
    m.PROC.mkdir(parents=True, exist_ok=True)
    out.to_parquet(m.PROC / "cl134_unusual_scores.parquet")

    key = out[out.decides]
    new = key[key.deciding]
    ratios = list(EARLIER.values()) + list(new.ratio)
    lines = [
        "# Calle 134: unusual-day results", "",
        "Produced by `src/model/cl134_unusual.py` under the plan in",
        "`cl134-unusual-days-plan.md`, which was written before these months were",
        "downloaded. Nothing was fitted to a test day. Exploratory.", "",
        f"**Overall: {overall(ratios)}.** A day passes when the simulation's error is "
        f"{PASS_RATIO:.2f} times the naive profile's or less.", "",
        "## Deciding days", "",
        "| Day | What | Naive MAE km/h | Simulation MAE km/h | Ratio | Result |",
        "|---|---|---|---|---|---|",
        "| 2019-02-07 | Car-free day (scored earlier) | 7.53 | 4.58 | 0.61 | Pass |",
        "| 2020-02-06 | Car-free day (scored earlier) | 5.02 | 5.02 | 1.00 | Fail |"]
    for r in new.itertuples():
        lines.append(f"| {r.day} | {r.case} | {r.mae / r.ratio:.2f} | {r.mae:.2f} | {r.ratio:.2f} | "
                     f"{verdict(r.mae, r.mae / r.ratio)} |")
    lines += ["", "## Reported alongside (not deciding)", "",
              "| Day | What | Naive MAE km/h | Simulation MAE km/h | Ratio |", "|---|---|---|---|---|"]
    for r in key[~key.deciding].itertuples():
        lines.append(f"| {r.day} | {r.case} | {r.mae / r.ratio:.2f} | {r.mae:.2f} | {r.ratio:.2f} |")
    lines += ["", "## Every prediction, 06:00-20:00", "",
              "| Day | Prediction | MAE km/h | MAPE % | Median predicted | Median measured | Segment-hours |",
              "|---|---|---|---|---|---|---|"]
    for r in out.itertuples():
        mark = " (decides)" if r.decides and r.deciding else ""
        lines.append(f"| {r.day} | {r.prediction}{mark} | {r.mae:.2f} | {r.mape_pct:.1f} | "
                     f"{r.median_pred:.1f} | {r.median_obs:.1f} | {r.n} |")
    if notes:
        lines += ["", "## Missing data", ""] + [f"- {n}" for n in notes]
    (m.DOCS / "cl134-unusual-days-results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
