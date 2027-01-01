"""Phase 2: the speed-response model on every sensor segment. Exploratory.

Model, test days, multipliers and pass marks are fixed in
docs/phase2-plan.md, written before the test months were downloaded.

Per segment and hour: profile = median hourly speed over the training days
(the naive profile); free = fastest profile hour; demand index
x = (free / profile - 1) ** (1/4); prediction under a demand multiplier m is
free / (1 + (m * x) ** 4). With m = 1 this is the profile itself.

Writes data/processed/citywide_scores.parquet and docs/phase2-results.md.

Run:  PYTHONPATH=src uv run python src/model/citywide.py
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from model.baseline import PROCESSED, ROOT
from model.carfree_screen import MIN_SEGMENTS, load

EXPONENT = 4.0
PASS_RATIO = 0.80
MIN_TRAIN_DAYS = 5
HOURS = list(range(6, 20))
CL134 = {1000196, 1000195, 1000229, 1000233, 1000235, 1000237,
         1000238, 1000236, 1000194, 1000234, 1000230, 1000197}


def _weekdays(year: int, month: int, skip: set[int]) -> list[dt.date]:
    days = pd.date_range(dt.date(year, month, 1), periods=31)
    return [d.date() for d in days if d.month == month and d.day_of_week < 5 and d.day not in skip]


# label, test day, training days, restricted hours, multipliers (first decides), deciding
CASES = [
    ("Stay-at-home drill", dt.date(2020, 3, 20), [dt.date(2020, 3, d) for d in range(2, 14)],
     range(6, 20), (0.15,), True),
    ("Car-free day", dt.date(2022, 9, 22), _weekdays(2022, 9, {22}), range(6, 20), (0.74, 0.55), True),
    ("Car-free day", dt.date(2019, 2, 7), _weekdays(2019, 2, {7}), range(6, 19), (0.74,), False),
    ("Car-free day", dt.date(2020, 2, 6), _weekdays(2020, 2, {6}), range(6, 19), (0.74,), False),
]


def profile_of(train: pd.DataFrame, min_days: int = MIN_TRAIN_DAYS) -> pd.DataFrame:
    """Median hourly speed per segment; cells with too few days are empty."""
    cell = train.groupby(["tid", "hour"])["speed_kmh"].agg(["median", "count"])
    return cell["median"].where(cell["count"] >= min_days).unstack("hour").reindex(columns=HOURS)


def predict(profile: pd.DataFrame, multiplier: float, hours=HOURS, free_factor: float = 1.0) -> pd.DataFrame:
    """Speed per segment and hour when demand is multiplied in `hours`."""
    free = profile.max(axis=1) * free_factor
    x = (profile.rdiv(free, axis=0) - 1.0).clip(lower=0) ** (1.0 / EXPONENT)
    out = profile.copy()
    cols = [h for h in hours if h in out.columns]
    out[cols] = (1.0 / (1.0 + (multiplier * x[cols]) ** EXPONENT)).mul(free, axis=0)
    return out


def errors(pred: pd.DataFrame, day: pd.DataFrame) -> pd.DataFrame:
    p = pred.stack().rename("pred").reset_index()
    e = day.merge(p, on=["tid", "hour"]).dropna(subset=["pred", "speed_kmh"])
    e["abs_err"] = (e["pred"] - e["speed_kmh"]).abs()
    return e


def summary(e: pd.DataFrame) -> dict:
    return {"mae": float(e["abs_err"].mean()), "mape_pct": float((e["abs_err"] / e["speed_kmh"]).mean() * 100),
            "median_pred": float(e["pred"].median()), "median_obs": float(e["speed_kmh"].median()),
            "segments": int(e["tid"].nunique()), "n": int(len(e))}


def verdict(ratios: list[float]) -> str:
    passes = sum(r <= PASS_RATIO for r in ratios)
    if ratios and passes == len(ratios):
        return "Pass"
    return "Partly" if passes else "No"


def main() -> None:
    obs = load()
    rows, corridor_rows = [], []
    for label, day, train_days, hours, multipliers, deciding in CASES:
        train = obs[obs["date"].isin(train_days)]
        test = obs[obs["date"] == day]
        prof = profile_of(train)
        base = {"case": label, "day": str(day), "deciding": deciding,
                "train_days": int(train["date"].nunique())}
        naive = errors(prof, test)
        if naive.empty:
            rows.append({**base, "prediction": "missing data"})
            continue
        preds = [("Naive profile", prof, False)]
        for i, m in enumerate(multipliers):
            preds.append((f"Model, demand x {m}", predict(prof, m, hours), i == 0))
        preds.append((f"Model, demand x {multipliers[0]}, free-flow x 1.2",
                      predict(prof, multipliers[0], hours, 1.2), False))
        n_mae = naive["abs_err"].mean()
        for name, p, decides in preds:
            e = errors(p, test)
            rows.append({**base, "prediction": name, "decides": decides, "scope": "All segments",
                         "ratio": e["abs_err"].mean() / n_mae, **summary(e)})
            if decides:
                rest, rest_naive = e[~e["tid"].isin(CL134)], naive[~naive["tid"].isin(CL134)]
                rows.append({**base, "prediction": name, "decides": False, "scope": "Without Calle 134",
                             "ratio": rest["abs_err"].mean() / rest_naive["abs_err"].mean(), **summary(rest)})
                both = e.groupby("corridor")["abs_err"].agg(["mean", "size"]).join(
                    naive.groupby("corridor")["abs_err"].mean().rename("naive"))
                segs = e.groupby("corridor")["tid"].nunique()
                both = both[segs.reindex(both.index) >= MIN_SEGMENTS]
                for corridor, r in both.iterrows():
                    corridor_rows.append({"day": str(day), "corridor": corridor, "segments": int(segs[corridor]),
                                          "naive_mae": r["naive"], "model_mae": r["mean"],
                                          "ratio": r["mean"] / r["naive"]})

    # Context: how well the naive profile holds on later normal weekdays.
    feb = profile_of(obs[obs["date"].isin(_weekdays(2019, 2, {7}))])
    march = obs[(obs["day_type"] == "weekday") & np.array([d.year == 2019 and d.month == 3 for d in obs["date"]])]
    ctx = errors(feb, march)
    context = {**summary(ctx), "days": int(march["date"].nunique())} if len(ctx) else None

    out = pd.DataFrame(rows)
    cor = pd.DataFrame(corridor_rows)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out.to_parquet(PROCESSED / "citywide_scores.parquet")
    cor.to_parquet(PROCESSED / "citywide_corridors.parquet")

    key = out[(out["decides"] == True) & (out["scope"] == "All segments")]  # noqa: E712
    deciding = key[key["deciding"]]
    result = verdict(list(deciding["ratio"]))
    lines = [
        "# Phase 2: city-wide model results", "",
        "Produced by `src/model/citywide.py` under `phase2-plan.md`, which was written",
        "before the test months were downloaded. Exploratory; nothing is calibrated.", "",
        f"**Phase 2 result: {result}.** A day passes when the model's error is "
        f"{PASS_RATIO:.2f} times the naive profile's or less; both deciding days must pass.", "",
        "## By day, all segments, 06:00-20:00", "",
        "| Day | What | Decides | Segments | Naive MAE km/h | Model MAE km/h | Ratio | Result | Median predicted | Median measured |",
        "|---|---|---|---|---|---|---|---|---|---|"]
    for r in key.itertuples():
        lines.append(f"| {r.day} | {r.case} | {'yes' if r.deciding else 'no'} | {r.segments} | {r.mae / r.ratio:.2f} | "
                     f"{r.mae:.2f} | {r.ratio:.2f} | {'Pass' if r.ratio <= PASS_RATIO else 'Fail'} | "
                     f"{r.median_pred:.1f} | {r.median_obs:.1f} |")
    lines += ["", "## Share of corridors where the model beats the naive profile", "",
              f"Corridors with at least {MIN_SEGMENTS} segments.", "",
              "| Day | Corridors | Model better | Model at or below 0.80 x naive |", "|---|---|---|---|"]
    for day, g in cor.groupby("day"):
        lines.append(f"| {day} | {len(g)} | {(g.ratio < 1).sum()} | {(g.ratio <= PASS_RATIO).sum()} |")
    lines += ["", "## Every prediction", "",
              "| Day | Scope | Prediction | MAE km/h | MAPE % | Ratio to naive | Median predicted | Median measured | Segment-hours |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in out.dropna(subset=["mae"]).itertuples():
        lines.append(f"| {r.day} | {r.scope} | {r.prediction} | {r.mae:.2f} | {r.mape_pct:.1f} | {r.ratio:.2f} | "
                     f"{r.median_pred:.1f} | {r.median_obs:.1f} | {r.n:,} |")
    lines += ["", "## Normal days (context only)", ""]
    if context:
        lines.append(f"On normal days the model is the naive profile. The February 2019 profile scored "
                     f"against {context['days']} normal weekdays of March 2019: MAE {context['mae']:.2f} km/h, "
                     f"MAPE {context['mape_pct']:.1f}%, {context['segments']} segments.")
    else:
        lines.append("March 2019 data missing; no normal-day figure.")
    (ROOT / "docs" / "phase2-results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
