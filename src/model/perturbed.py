"""Score rungs 1 and 2 on the car-free days. Exploratory.

Rules are those of docs/validation-plan.md and its Amendment 1:

- both rungs are built from training days only (1 Feb - 31 Jul 2019);
- the volume-delay rung's hourly demand ratio is multiplied by a number
  fixed from public sources (0.74 decides, 0.55 is reported alongside) in
  the hours that start inside the day's restriction;
- scoring is daytime, 06:00-20:00;
- a day is a test only if the naive profile's daytime MAE on it is above the
  95th percentile of its daily daytime MAE over the held-out normal days;
- pass: volume-delay daytime MAE <= 0.80 x the naive profile's.

Needs data/processed/heldout_errors.parquet (run evaluate.py first).
Writes docs/perturbed-results.md.

Run:  PYTHONPATH=src uv run python src/model/perturbed.py
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from model.baseline import PROCESSED, RAW, ROOT, STRETCH_TIDS, clean, load_raw
from model.vdf import TRAIN_END, TRAIN_START, fit_on, predict, score

PRIMARY, SENSITIVITY = 0.74, 0.55
PASS_RATIO = 0.80
DAY_START, DAY_END = 360, 1200  # 06:00-20:00

# day -> last hour (inclusive) whose start is inside the restriction, which
# began at 05:00 on both days (19:30 end in 2019, 21:00 end in 2020).
CAR_FREE = {dt.date(2019, 2, 7): 19, dt.date(2020, 2, 6): 20}


def hourly_multiplier(m: float, last_hour: int) -> np.ndarray:
    out = np.ones(24)
    out[5:last_hour + 1] = m
    return out


def daytime(e: pd.DataFrame) -> pd.DataFrame:
    return e[(e["tod_min"] >= DAY_START) & (e["tod_min"] < DAY_END)]


def mae_mape(e: pd.DataFrame) -> tuple[float, float]:
    return float(e["abs_err"].mean()), float(e["pct_err"].mean())


def informative_threshold() -> float:
    h = pd.read_parquet(PROCESSED / "heldout_errors.parquet")
    h = h[(h["tod_min"] >= DAY_START) & (h["tod_min"] < DAY_END)]
    return float(h.groupby("date")["naive_abs_err"].mean().quantile(0.95))


def main() -> None:
    obs19 = pd.read_parquet(PROCESSED / "bitcarrier_caracas_2019.parquet")
    feb20 = clean(load_raw([str(RAW / "Velocidades_Bitcarrier_Febrero_2020.jsonl")]),
                  start=dt.date(2020, 2, 1), end=dt.date(2020, 2, 29))
    obs = pd.concat([obs19, feb20], ignore_index=True)
    obs = obs[obs["tid"].isin(STRETCH_TIDS)]

    wk = obs[obs["day_type"] == "weekday"]
    train = wk[(wk["date"] >= TRAIN_START) & (wk["date"] <= TRAIN_END)]
    params, prof = fit_on(train, train["date"].unique())
    naive = prof.rename(columns={"speed_median": "speed_pred"})[["tid", "tod_min", "speed_pred"]]
    threshold = informative_threshold()

    rows, verdicts, detail = [], [], ""
    for day, last_hour in CAR_FREE.items():
        d = daytime(obs[obs["date"] == day])
        preds = {
            "Naive profile": naive,
            "Volume-delay, demand unchanged": predict(params),
            f"Volume-delay, demand × {PRIMARY} (decides)": predict(params, hourly_multiplier(PRIMARY, last_hour)),
            f"Volume-delay, demand × {SENSITIVITY} (alongside)": predict(params, hourly_multiplier(SENSITIVITY, last_hour)),
        }
        res = {}
        for name, p in preds.items():
            e = score(d, p)
            res[name] = (*mae_mape(e), float((e["speed_pred"] - e["speed_kmh"]).mean()),
                         float(e["speed_pred"].median()))
            rows.append((day, name, len(e)) + res[name])
        naive_mae = res["Naive profile"][0]
        primary_mae = res[f"Volume-delay, demand × {PRIMARY} (decides)"][0]
        informative = naive_mae > threshold
        ratio = primary_mae / naive_mae
        if not informative:
            outcome = "Uninformative"
        else:
            outcome = "Pass" if ratio <= PASS_RATIO else "Fail"
        verdicts.append((day, naive_mae, informative, ratio, outcome))
        cover = len(d) / (len(STRETCH_TIDS) * (DAY_END - DAY_START) // 15)
        detail += (f"- **{day}:** {len(d)} daytime observations ({100 * cover:.0f}% of bins), "
                   f"observed median speed {d['speed_kmh'].median():.1f} km/h.\n")

    # Control: normal weekdays of February 2020, same training-period fit.
    ctl = daytime(wk[(wk["date"] >= dt.date(2020, 2, 1)) & (wk["date"] <= dt.date(2020, 2, 29))])
    c_naive, c_vdf = score(ctl, naive), score(ctl, predict(params))
    c_daily = c_naive.groupby("date")["abs_err"].mean()

    t = "| Day | Prediction | n | MAE 06–20h | MAPE 06–20h | Bias | Median predicted |\n|---|---|---|---|---|---|---|\n"
    for day, name, n, mae, mape, bias, med in rows:
        t += f"| {day} | {name} | {n} | {mae:.2f} km/h | {100 * mape:.1f}% | {bias:+.2f} | {med:.1f} km/h |\n"
    v = "| Day | Naive MAE 06–20h | Above the threshold? | Volume-delay × 0.74 ÷ naive | Result |\n|---|---|---|---|---|\n"
    for day, nm, inf, ratio, outcome in verdicts:
        v += f"| {day} | {nm:.2f} km/h | {'yes' if inf else 'no'} | {ratio:.2f} | **{outcome}** |\n"

    md = f"""# Perturbed-day results — car-free days

Generated by `src/model/perturbed.py`. **Exploratory.** Rules are those of
`validation-plan.md` and its Amendment 1. Both rungs are built from
{TRAIN_START} to {TRAIN_END} only. Scoring is daytime, 06:00–20:00.

Threshold for a day to count as a test: naive daytime MAE above
**{threshold:.2f} km/h** (95th percentile over the held-out normal days).
Pass: volume-delay MAE ≤ {PASS_RATIO:.2f} × naive MAE, using demand × {PRIMARY}.

## Result

{v}
"Uninformative" means the naive profile predicted the car-free day about as
well as an ordinary day, so the day cannot separate a good model from a bad
one under the plan. The ratio column is still shown: with the published
demand cut applied, the volume-delay rung is several times worse than the
naive profile, because it predicts a large speed-up that the sensors did not
record on this stretch.

## All predictions

Bias is predicted minus observed, in km/h.

{t}
## Observations

{detail}
## Control: normal weekdays of February 2020

Same training-period fit, no demand change, daytime.

- {ctl['date'].nunique()} weekdays, {len(ctl):,} observations.
- Naive profile: MAE {mae_mape(c_naive)[0]:.2f} km/h, MAPE {100 * mae_mape(c_naive)[1]:.1f}%, bias {(c_naive['speed_pred'] - c_naive['speed_kmh']).mean():+.2f} km/h.
- Volume-delay, demand unchanged: MAE {mae_mape(c_vdf)[0]:.2f} km/h, MAPE {100 * mae_mape(c_vdf)[1]:.1f}%.
- Naive daily MAE over those days: median {c_daily.median():.2f}, maximum {c_daily.max():.2f} km/h.
"""
    (ROOT / "docs" / "perturbed-results.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
