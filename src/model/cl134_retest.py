"""Clean re-test of the frozen Calle 134 model on April-October 2019.

The plan, pass marks and data rules are in docs/cl134-retest-plan.md, written
before these months were downloaded. Nothing is fitted here beyond what
uxsim_cl134.py already fits on February 2019.

Run:  PYTHONPATH=src python src/model/cl134_retest.py
"""
from __future__ import annotations

import datetime as dt

import pandas as pd

from model import uxsim_cl134 as m
from model.baseline import HOLIDAYS

MONTHS = {"Abril": 4, "Mayo": 5, "Junio": 6, "Julio": 7, "Agosto": 8, "Septiembre": 9, "Octubre": 10}
START, END = dt.date(2019, 4, 1), dt.date(2019, 10, 31)
PASS = (1.10, 3.0, 12.0)
MARGINAL = (1.25, 3.5, 15.0)


def load_test_days() -> pd.DataFrame:
    """Normal weekdays in the window, kept by their own timestamp."""
    parts = []
    for name, number in MONTHS.items():
        df = pd.read_json(m.RAW / f"Velocidades_Bitcarrier_{name}_2019.jsonl", lines=True)
        df = df[(df.TYPE == 1) & df.VEL_PROMEDIO.notna() & (df.VEL_PROMEDIO > 0)].copy()
        df["ts"] = pd.to_datetime(df.INICIO, unit="ms")
        df["other_file"] = (df.ts.dt.year != 2019) | (df.ts.dt.month != number)
        parts.append(df)
    df = pd.concat(parts)
    df["date"] = df.ts.dt.date
    df = df[(df.date >= START) & (df.date <= END)]
    # One row per segment and bin: the file named for the month first.
    df = df.sort_values(["TID", "ts", "other_file", "OBJECTID"]).drop_duplicates(["TID", "ts"])
    weekday = pd.to_datetime(df.date).dt.day_of_week < 5
    df = df[weekday & ~df.date.isin(HOLIDAYS)]
    df["hour"] = df.ts.dt.hour
    df["month"] = df.ts.dt.month
    return df.rename(columns={"TID": "tid", "VEL_PROMEDIO": "speed"})[
        ["tid", "ts", "date", "month", "hour", "speed"]]


def verdict(mae: float, mape: float, naive_mae: float, naive_mape: float) -> tuple[str, bool]:
    """Pass / Marginal / Fail, and whether the ratio test alone decided."""
    drift = naive_mae > PASS[1] or naive_mape > PASS[2]
    for label, (ratio, cap_mae, cap_mape) in (("Pass", PASS), ("Marginal", MARGINAL)):
        if mae <= ratio * naive_mae and (drift or (mae <= cap_mae and mape <= cap_mape)):
            return label, drift
    return "Fail", drift


def main() -> None:
    feb = m.load_month("Febrero_2019")
    lengths = feb.groupby("tid").length.first().to_dict()
    profile = m.hourly_profile(m.normal_weekdays(feb))
    params = m.fit(profile)
    curve = m.curve_speed(params)
    sim, _ = m.simulate(params, lengths)
    days = load_test_days()
    days = days[days.tid.isin(profile.index)]
    preds = [("Naive profile", profile), ("Curve alone", curve), ("Simulation", sim)]

    def table(sub: pd.DataFrame, hours) -> dict:
        return {name: m.score(p, sub, hours) for name, p in preds}

    day = table(days, range(6, 20))
    full = table(days, range(24))
    label, drift = verdict(day["Simulation"]["mae"], day["Simulation"]["mape_pct"],
                           day["Naive profile"]["mae"], day["Naive profile"]["mape_pct"])
    ratio = day["Simulation"]["mae"] / day["Naive profile"]["mae"]

    rows = []
    for scope, t in (("06:00-20:00", day), ("00:00-24:00", full)):
        for name, s in t.items():
            rows.append({"scope": scope, "month": "all", "prediction": name, **s})
    for month, sub in days.groupby("month"):
        for name, s in table(sub, range(6, 20)).items():
            rows.append({"scope": "06:00-20:00", "month": f"2019-{int(month):02d}", "prediction": name,
                         "n_days": int(sub.date.nunique()), **s})
    m.PROC.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(m.PROC / "cl134_retest_scores.parquet")

    n_days = int(days.date.nunique())
    lines = [
        "# Calle 134: clean re-test results", "",
        "Produced by `src/model/cl134_retest.py` under the plan in",
        "`cl134-retest-plan.md`, which was written before these months were",
        "downloaded. Model and naive profile are both from February 2019; nothing",
        "was refitted. Exploratory: this is a normal-day test only.", "",
        f"Test days: {n_days} normal weekdays, {days.date.min()} to {days.date.max()}, "
        f"{len(days):,} 15-minute rows on twelve segments.", "",
        f"**Result: {label}.** Simulation {day['Simulation']['mae']:.2f} km/h against "
        f"{day['Naive profile']['mae']:.2f} for the naive profile, a ratio of {ratio:.3f} "
        f"(pass is 1.10 or less, marginal 1.25 or less). "
        + ("The naive profile itself exceeds 3.0 km/h or 12% on these days, so by the plan "
           "this is reported as drift and the ratio alone decided."
           if drift else "The absolute cut-offs applied as well."), "",
        "## Pooled over all test days", "",
        "| Hours | Prediction | MAE km/h | MAPE % | Median predicted | Median measured | Segment-hours |",
        "|---|---|---|---|---|---|---|"]
    for scope, t in (("06:00-20:00 (decides)", day), ("00:00-24:00", full)):
        for name, s in t.items():
            lines.append(f"| {scope} | {name} | {s['mae']:.2f} | {s['mape_pct']:.1f} | "
                         f"{s['median_pred']:.1f} | {s['median_obs']:.1f} | {s['n']:,} |")
    lines += ["", "## By month, 06:00-20:00", "",
              "| Month | Days | Naive MAE | Curve MAE | Simulation MAE | Simulation / naive |",
              "|---|---|---|---|---|---|"]
    for month, sub in days.groupby("month"):
        t = table(sub, range(6, 20))
        lines.append(f"| 2019-{int(month):02d} | {sub.date.nunique()} | {t['Naive profile']['mae']:.2f} | "
                     f"{t['Curve alone']['mae']:.2f} | {t['Simulation']['mae']:.2f} | "
                     f"{t['Simulation']['mae'] / t['Naive profile']['mae']:.2f} |")
    (m.DOCS / "cl134-retest-results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
