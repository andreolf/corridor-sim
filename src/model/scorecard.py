"""Phase 4: score the frozen metro scenario against measured speeds.

Cannot be run before Metro Line 1 opens (planned March 2028) and before the
city publishes speeds for the months after. Public speed data currently ends
in November 2022.

Method, fixed on 2027-01-01 with the scenario:

- "After" speeds: the weekday profile (median hourly speed per segment) of
  the months given, built the same way as the base.
- Metro effect = mean change on the metro segments minus mean change on all
  other segments. The other segments are the control: they carry whatever
  changed across the whole city between 2022 and the opening.
- Each scenario level is scored by how far its predicted change is from that
  measured effect. "No change" is scored the same way, as the naive answer.

Run:  PYTHONPATH=src uv run python src/model/scorecard.py <YYYY-MM> [<YYYY-MM> ...]
      (the months must already be in data/raw/bitcarrier_citywide_hourly)
"""
from __future__ import annotations

import sys

import pandas as pd

from model.baseline import ROOT

LEVELS = ["low", "central", "high"]


def score(scenario: pd.DataFrame, base: pd.DataFrame, after: pd.DataFrame) -> dict:
    """scenario: tid, hour, base_kmh, low_kmh, central_kmh, high_kmh.
    base, after: tid, hour and a speed column (base_kmh, after_kmh), all segments."""
    both = base.merge(after, on=["tid", "hour"]).dropna()
    both["change"] = both["after_kmh"] - both["base_kmh"]
    metro = both[both["tid"].isin(scenario["tid"])]
    control = both[~both["tid"].isin(scenario["tid"])]
    if metro.empty or control.empty:
        raise ValueError("need measured speeds on both metro and control segments")
    effect = float(metro["change"].mean() - control["change"].mean())
    s = scenario.merge(metro[["tid", "hour"]], on=["tid", "hour"])
    predicted = {"no change": 0.0, **{k: float((s[f"{k}_kmh"] - s["base_kmh"]).mean()) for k in LEVELS}}
    miss = {k: abs(v - effect) for k, v in predicted.items()}
    return {"metro_change": float(metro["change"].mean()), "control_change": float(control["change"].mean()),
            "measured_effect": effect, "predicted": predicted, "miss": miss,
            "closest": min(miss, key=miss.get), "metro_segments": int(metro["tid"].nunique()),
            "control_segments": int(control["tid"].nunique())}


def main(months: list[str]) -> None:
    from model.carfree_screen import load
    from model.citywide import profile_of

    if not months:
        raise SystemExit(__doc__)
    obs = load()
    ym = pd.Series([f"{d.year}-{d.month:02d}" for d in obs["date"]], index=obs.index)
    days = obs[ym.isin(months) & (pd.to_datetime(obs["date"]).dt.day_of_week < 5)]
    if days.empty:
        raise SystemExit(f"No speeds for {months}. Missing data is a finding; nothing is filled in.")
    after = profile_of(days).stack().rename("after_kmh").reset_index()
    r = score(pd.read_csv(ROOT / "scenario" / "metro_line1_scenario.csv"),
              pd.read_csv(ROOT / "scenario" / "base_profile_2022-09.csv"), after)
    for k, v in r.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main(sys.argv[1:])
