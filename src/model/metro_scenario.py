"""Phase 3: a what-if scenario for Metro Line 1. Exploratory, not a forecast.

Question: if Metro Line 1 takes a stated share of car and motorbike trips off
the roads it runs along, what does the Phase 2 speed-response model say
happens to speeds there?

No public figure was found for that share, so three levels are shown (5%,
10%, 20%). They are assumptions, not estimates. The share is turned into a
demand multiplier with the one measured anchor available: on a car-free day,
with private cars and motorbikes restricted, city sensors counted 0.74 of
normal traffic (docs/validation-plan.md). Removing a share s of those trips
is taken as multiplier 1 - s * (1 - 0.74).

Base speeds are the weekday profile of September 2022, the latest month
downloaded. The script also reports how the model did on these same
segments on the three car-free days, which is the only direct evidence on
whether these roads respond to less car traffic.

Writes scenario/metro_line1_scenario.csv and scenario/base_profile_2022-09.csv
(frozen, committed),
data/processed/metro_scenario_check.parquet and docs/metro-scenario.md.

Run:  PYTHONPATH=src uv run python src/model/metro_scenario.py
"""
from __future__ import annotations

import datetime as dt

import pandas as pd

from model.baseline import PROCESSED, ROOT
from model.carfree_screen import load
from model.citywide import CASES, HOURS, errors, predict, profile_of, _weekdays

FROZEN = dt.date(2027, 1, 1)
CAR_FREE_MULTIPLIER = 0.74
SHARES = {"low": 0.05, "central": 0.10, "high": 0.20}
PEAKS = {"Morning peak, 06:00-09:00": range(6, 9), "Midday, 11:00-14:00": range(11, 14),
         "Evening peak, 16:00-19:00": range(16, 19), "All day, 06:00-20:00": HOURS}

# Sensor segments on the roads Line 1 follows, chosen by road name and cross
# streets from the speed data (the OpenStreetMap alignment could not be
# downloaded on 2027-01-01). Both directions.
METRO = {
    "Av. Villavicencio (Av. Primero de Mayo to Calle 57B Sur)": [1002273, 1002276, 1002323, 1002324],
    "Av. Primero de Mayo (Av. Villavicencio to NQS)": [
        1001060, 1001061, 1001058, 1001059, 1001056, 1001057, 1000757, 1000758,
        1000756, 1000955, 1000755, 1000956],
    "Calle 1 (Carrera 25 to Av. Caracas)": [1000678, 1000679, 1000296, 1000297],
    "Av. Caracas (Calle 1 to Calle 72)": [
        1000292, 1000293, 1000290, 1000291, 1000288, 1000289, 1000286, 1000287,
        1000262, 1000263, 1000272, 1000273, 1000249, 1000250, 1000247, 1000248,
        1000264, 1000265, 1000266, 1000267, 1000268, 1001304, 1000269, 1001305,
        1000270, 1001718, 1000271, 1001719],
}
SEGMENTS = {t: road for road, tids in METRO.items() for t in tids}


def multiplier(share: float) -> float:
    """Demand multiplier when a share of car and motorbike trips is removed."""
    return 1.0 - share * (1.0 - CAR_FREE_MULTIPLIER)


def scenario(profile: pd.DataFrame) -> pd.DataFrame:
    """Long table: one row per metro segment and hour, base and scenario speeds."""
    base = profile[profile.index.isin(SEGMENTS)]
    out = base.stack().rename("base_kmh").reset_index()
    for name, share in SHARES.items():
        p = predict(base, multiplier(share)).stack().rename(f"{name}_kmh").reset_index()
        out = out.merge(p, on=["tid", "hour"])
    out["road"] = out["tid"].map(SEGMENTS)
    return out


def main() -> None:
    obs = load()
    profile = profile_of(obs[obs["date"].isin(_weekdays(2022, 9, {22}))])
    sc = scenario(profile)
    (ROOT / "scenario").mkdir(exist_ok=True)
    sc.round(2).to_csv(ROOT / "scenario" / "metro_line1_scenario.csv", index=False)
    # Base speeds for every segment, so the scorecard can use the rest of the city as a control.
    profile.stack().rename("base_kmh").reset_index().round(2).to_csv(
        ROOT / "scenario" / "base_profile_2022-09.csv", index=False)

    # How did the model do on these segments when car traffic really was cut?
    checks = []
    for label, day, train_days, hours, multipliers, _ in CASES:
        prof = profile_of(obs[obs["date"].isin(train_days)])
        test = obs[(obs["date"] == day) & obs["tid"].isin(SEGMENTS)]
        naive, model = errors(prof, test), errors(predict(prof, multipliers[0], hours), test)
        if naive.empty:
            continue
        checks.append({"day": str(day), "what": label, "multiplier": multipliers[0],
                       "segments": int(naive["tid"].nunique()),
                       "profile_kmh": naive["pred"].mean(), "measured_kmh": naive["speed_kmh"].mean(),
                       "model_kmh": model["pred"].mean(),
                       "naive_mae": naive["abs_err"].mean(), "model_mae": model["abs_err"].mean()})
    chk = pd.DataFrame(checks)
    chk["ratio"] = chk["model_mae"] / chk["naive_mae"]
    PROCESSED.mkdir(parents=True, exist_ok=True)
    chk.to_parquet(PROCESSED / "metro_scenario_check.parquet")

    lines = [
        "# Metro Line 1: what-if scenario", "",
        f"Frozen {FROZEN}. Produced by `src/model/metro_scenario.py`; the numbers are in",
        "`scenario/metro_line1_scenario.csv`. **This is a what-if scenario, not a",
        "forecast.** It says what the model gives for an assumed change in demand.",
        "It does not say what the metro will do.", "",
        "## Summary", "",
        f"- With 10% of car and motorbike trips removed, the model gives "
        f"{sc['central_kmh'].mean() - sc['base_kmh'].mean():+.1f} km/h over the day on a base of "
        f"{sc['base_kmh'].mean():.1f} km/h; with 20%, {sc['high_kmh'].mean() - sc['base_kmh'].mean():+.1f} km/h. "
        "By this model, on these assumptions, the effect on road speeds is small.",
        f"- The evidence for the model on these particular roads is weak. On the three car-free days its "
        f"error was {', '.join(f'{r:.2f}' for r in chk[chk['what'] == 'Car-free day']['ratio'])} times the naive "
        "profile's, against a pass mark of 0.80. It passed only on the stay-at-home drill, a far larger change "
        "than any of the levels here.",
        f"- Only {sc['tid'].nunique()} of the {len(SEGMENTS)} segments have September 2022 speeds; the rest are "
        "left out, not filled in.", "",
        "## What is assumed", "",
        "- **Where.** " + f"{len(SEGMENTS)} sensor segments on the roads Line 1 follows: "
        + "; ".join(f"{road} ({len(t)})" for road, t in METRO.items()) + ".",
        "- **How much.** No public figure was found for the share of car and motorbike",
        "  trips the metro removes from these roads. The Conpes 3900 evaluation gives",
        "  city-wide totals only (547 million fewer bus and car kilometres), and the",
        "  2017 demand study's modal-shift tables could not be opened. Three levels are",
        "  shown instead: 5%, 10% and 20% of car and motorbike trips. These are",
        "  assumptions.",
        f"- **Share to traffic.** On a car-free day sensors counted {CAR_FREE_MULTIPLIER} of normal",
        "  traffic. Removing a share s of car and motorbike trips is taken as a",
        f"  multiplier of 1 - s x {1 - CAR_FREE_MULTIPLIER:.2f}: "
        + ", ".join(f"{int(s * 100)}% gives {multiplier(s):.3f}" for s in SHARES.values()) + ".",
        "- **Base.** Weekday speeds of September 2022 (21 days), the latest month",
        "  downloaded. Public speed data ends in November 2022.", "",
        "## What the model gives", "",
        "Mean speed over the metro segments, km/h.", "",
        "| Hours | Base | 5% fewer trips | 10% fewer | 20% fewer |", "|---|---|---|---|---|"]
    for name, hours in PEAKS.items():
        s = sc[sc["hour"].isin(list(hours))]
        b = s["base_kmh"].mean()
        lines.append(f"| {name} | {b:.1f} | " + " | ".join(
            f"{s[f'{k}_kmh'].mean():.1f} ({s[f'{k}_kmh'].mean() - b:+.1f})" for k in SHARES) + " |")
    lines += ["", "By road, all day:", "", "| Road | Segments | Base | 10% fewer trips | 20% fewer |", "|---|---|---|---|---|"]
    for road, g in sc.groupby("road", sort=False):
        b = g["base_kmh"].mean()
        lines.append(f"| {road} | {g['tid'].nunique()} | {b:.1f} | {g['central_kmh'].mean():.1f} "
                     f"({g['central_kmh'].mean() - b:+.1f}) | {g['high_kmh'].mean():.1f} ({g['high_kmh'].mean() - b:+.1f}) |")
    lines += ["", "## Does the model work on these roads?", "",
              "The same segments on the days when car traffic really was cut. A ratio at",
              "or below 0.80 is the pass mark used everywhere else.", "",
              "| Day | What | Demand | Segments | Normal profile | Measured | Model | Model error / naive error |",
              "|---|---|---|---|---|---|---|---|"]
    for r in chk.itertuples():
        lines.append(f"| {r.day} | {r.what} | x {r.multiplier} | {r.segments} | {r.profile_kmh:.1f} | "
                     f"{r.measured_kmh:.1f} | {r.model_kmh:.1f} | {r.ratio:.2f} |")
    lines += ["", "## What is not in the scenario", "",
              "- The TransMilenio busway on Av. Caracas, and whatever happens to it and to",
              "  road space once the metro runs.",
              "- New trips that appear when a road gets faster.",
              "- Traffic moving to or from parallel roads.",
              "- Motorbikes, which are a growing share of traffic and are handled as cars.",
              "- Anything that changes between 2022 and the opening, including the works.",
              ""]
    (ROOT / "docs" / "metro-scenario.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
