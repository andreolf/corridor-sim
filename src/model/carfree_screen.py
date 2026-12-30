"""Car-free-day screen across all corridors. Exploratory.

Question: on which corridors did the measured speeds respond to a car-free
day at all? Only the naive profile is used; no model.

For each corridor (road name in the speed data) and each of the two months
holding a car-free day (February 2019, February 2020):

- observations are hourly mean speeds per segment, 06:00-20:00, from
  src/ingest/bitcarrier_citywide_hourly.py;
- the naive profile is the median by (segment, hour) over the normal
  weekdays of the same month;
- each normal weekday is scored against a profile built without it;
- the car-free day is scored against the profile from all normal weekdays;
- the corridor "responded" if the car-free day's MAE is above the 95th
  percentile of the normal days' MAE, the same rule as the validation plan.

Note the differences from the Phase 1 test: hourly not 15-minute, and the
profile comes from the same month, not from a separate training period.

Writes data/processed/carfree_screen.parquet, docs/car-free-day-screen.md
and figures/carfree_screen.png.

Run:  PYTHONPATH=src uv run python src/model/carfree_screen.py
"""
from __future__ import annotations

import datetime as dt
import glob
from pathlib import Path

import pandas as pd

from model.baseline import FIGURES, PROCESSED, ROOT, day_type

RAW = ROOT / "data" / "raw" / "bitcarrier_citywide_hourly"
CAR_FREE = [dt.date(2019, 2, 7), dt.date(2020, 2, 6)]
MIN_SEGMENTS = 4        # corridors with fewer segments are listed but not ranked
MIN_DAY_COVERAGE = 0.5  # a day needs this share of the corridor's usual cells
MIN_NORMAL_DAYS = 10
ALIASES = {"CARACAS": "AV.CARACAS"}


def load(raw_dir: Path = RAW) -> pd.DataFrame:
    files = sorted(glob.glob(str(raw_dir / "*" / "*.jsonl")))
    if not files:
        raise SystemExit(f"No files in {raw_dir}. Run src/ingest/bitcarrier_citywide_hourly.py first.")
    df = pd.concat((pd.read_json(f, lines=True) for f in files), ignore_index=True)
    df = df[df["speed_mean"].notna() & (df["speed_mean"] > 0)]
    out = pd.DataFrame({
        "corridor": df["NAME_FROM"].str.strip().replace(ALIASES),
        "tid": df["TID"].astype("int64"),
        "date": pd.to_datetime(df["date"]).dt.date,
        "hour": df["HORA"].astype("int16"),
        "speed_kmh": df["speed_mean"].astype("float64"),
    })
    # One value per (segment, day, hour); a segment listed under two labels is averaged.
    out = out.groupby(["corridor", "tid", "date", "hour"], as_index=False)["speed_kmh"].mean()
    out["day_type"] = [day_type(d) for d in out["date"]]
    return out


def _score(day_obs: pd.DataFrame, others: pd.DataFrame) -> pd.DataFrame:
    prof = others.groupby(["tid", "hour"])["speed_kmh"].median().rename("profile")
    e = day_obs.join(prof, on=["tid", "hour"], how="inner")
    e["abs_err"] = (e["speed_kmh"] - e["profile"]).abs()
    e["rel_change"] = e["speed_kmh"] / e["profile"] - 1.0
    return e


def screen_corridor(obs: pd.DataFrame, car_free_day: dt.date) -> dict | None:
    """Screen one corridor in the month of `car_free_day`. None if unusable."""
    m = obs[[d.year == car_free_day.year and d.month == car_free_day.month for d in obs["date"]]]
    cf = m[m["date"] == car_free_day]
    normal = m[m["day_type"] == "weekday"]
    if cf.empty or normal.empty:
        return None
    cells = normal.groupby("date").size()
    usual = cells.max()
    good_days = cells[cells >= MIN_DAY_COVERAGE * usual].index
    normal = normal[normal["date"].isin(good_days)]
    if len(good_days) < MIN_NORMAL_DAYS or len(cf) < MIN_DAY_COVERAGE * usual:
        return None

    daily = {}
    for d in good_days:
        e = _score(normal[normal["date"] == d], normal[normal["date"] != d])
        if len(e):
            daily[d] = e["abs_err"].mean()
    daily = pd.Series(daily)
    e = _score(cf, normal)
    if e.empty or daily.empty:
        return None
    threshold = float(daily.quantile(0.95))
    mae = float(e["abs_err"].mean())
    return {
        "car_free_day": car_free_day,
        "segments": int(e["tid"].nunique()),
        "normal_days": int(len(daily)),
        "cells": int(len(e)),
        "profile_speed": float(e["profile"].mean()),
        "observed_speed": float(e["speed_kmh"].mean()),
        "speed_change": float(e["speed_kmh"].mean() / e["profile"].mean() - 1.0),
        "mae": mae,
        "normal_mae_median": float(daily.median()),
        "threshold": threshold,
        "responded": bool(mae > threshold),
    }


def screen(obs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for corridor, g in obs.groupby("corridor"):
        for day in CAR_FREE:
            r = screen_corridor(g, day)
            if r:
                rows.append({"corridor": corridor, **r})
    return pd.DataFrame(rows)


def plot(res: pd.DataFrame, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, grid = "#191919", "#666666", "#e6e6e6"
    colors = {2019: "#257de0", 2020: "#f47230"}
    r = res[res["segments"] >= MIN_SEGMENTS].copy()
    r["year"] = [d.year for d in r["car_free_day"]]
    order = r.groupby("corridor")["speed_change"].mean().sort_values().index.tolist()
    ypos = {c: i for i, c in enumerate(order)}

    fig, ax = plt.subplots(figsize=(9, max(4, 0.32 * len(order) + 1.8)))
    for c in order:
        v = r.loc[r["corridor"] == c, "speed_change"] * 100
        if len(v) == 2:
            ax.plot(v, [ypos[c]] * 2, color="#cccccc", lw=1.5, zorder=1)
    for year, g in r.groupby("year"):
        y = g["corridor"].map(ypos)
        x = g["speed_change"] * 100
        filled = g["responded"].to_numpy()
        ax.scatter(x[filled], y[filled], s=70, color=colors[year], edgecolor="white", lw=1.5,
                   zorder=3, label=f"{year}: responded")
        ax.scatter(x[~filled], y[~filled], s=70, facecolor="white", edgecolor=colors[year], lw=1.8,
                   zorder=3, label=f"{year}: within normal range")
    ax.axvline(0, color=muted, lw=1)
    ax.set_ylim(-1.2, len(order) - 0.3)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=9, color=ink)
    for lab in ax.get_yticklabels():
        if lab.get_text() == "AV.CARACAS":
            lab.set_fontweight("bold")
    ax.set_xlabel("Daytime speed on the car-free day against the same month's weekday profile (%)",
                  fontsize=9, color=muted)
    ax.grid(True, axis="x", color=grid, lw=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(colors=muted, length=0)
    ax.legend(loc="lower right", fontsize=8, frameon=False, labelcolor=ink)
    fig.suptitle("Car-free days: how much did each corridor's measured speed change? (exploratory)",
                 x=0.02, ha="left", fontsize=12, fontweight="bold", color=ink)
    fig.text(0.02, 0.945 if len(order) > 12 else 0.9,
             "7 Feb 2019 and 6 Feb 2020, 06:00–20:00. Filled: error above the 95th percentile of "
             "normal weekdays.\nSource: SDM Bogotá, Bitcarrier speeds, CC-BY-4.0.",
             fontsize=8.5, color=muted, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.93 if len(order) > 12 else 0.86))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def main() -> None:
    obs = load()
    res = screen(obs)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    res.to_parquet(PROCESSED / "carfree_screen.parquet", index=False)
    plot(res, FIGURES / "carfree_screen.png")

    ranked = res[res["segments"] >= MIN_SEGMENTS]
    small = res[res["segments"] < MIN_SEGMENTS]
    summary = ""
    for day in CAR_FREE:
        g = ranked[ranked["car_free_day"] == day]
        w = (g["speed_change"] * g["cells"]).sum() / g["cells"].sum()
        summary += (f"- **{day}:** {len(g)} corridors screened; {int(g['responded'].sum())} responded; "
                    f"median speed change {100 * g['speed_change'].median():+.1f}%, "
                    f"observation-weighted mean {100 * w:+.1f}%.\n")
    car = ranked[ranked["corridor"] == "AV.CARACAS"].sort_values("car_free_day")
    caracas = " and ".join(f"{100 * r.speed_change:+.1f}% on {r.car_free_day}" for r in car.itertuples())
    both = ranked.groupby("corridor")["responded"].agg(["sum", "count"])
    twice = sorted(both[(both["sum"] == 2)].index)
    never = sorted(both[(both["sum"] == 0) & (both["count"] == 2)].index)

    t = ("| Corridor | Day | Segments | Normal days | Profile km/h | Observed km/h | Change | "
         "MAE | Threshold | Responded |\n|---|---|---|---|---|---|---|---|---|---|\n")
    for _, r in ranked.sort_values(["speed_change"], ascending=False).iterrows():
        t += (f"| {r.corridor} | {r.car_free_day} | {r.segments} | {r.normal_days} | {r.profile_speed:.1f} | "
              f"{r.observed_speed:.1f} | {100 * r.speed_change:+.1f}% | {r.mae:.2f} | {r.threshold:.2f} | "
              f"{'yes' if r.responded else 'no'} |\n")

    md = f"""# Car-free-day screen across corridors

Generated by `src/model/carfree_screen.py`. **Exploratory.** No model is
involved: this only asks where the measured speeds changed on a car-free day.

Method: hourly mean speeds per segment, 06:00–20:00. The profile is the
median over the normal weekdays of the same month. A corridor "responded" if
the car-free day's error against that profile is above the 95th percentile
of the errors of normal weekdays, each scored against a profile built
without it. Corridors with fewer than {MIN_SEGMENTS} segments are not ranked
({small['corridor'].nunique()} such corridors). This differs from the Phase 1
test, which used 15-minute data and a separate training period.

![Speed change by corridor](../figures/carfree_screen.png)

## Summary

{summary}
- "Responded" only means the day was unusual. It includes corridors that
  were **slower** on the car-free day (see the bottom of the table).
- With about 19 normal days per month the threshold is rough, and about 1
  corridor in 20 would be flagged by chance.
- Av. Caracas as a whole (all its segments, not only Calle 32–63) changed by
  {caracas}.

- Responded on both days: {', '.join(twice) if twice else 'none'}.
- Screened on both days and responded on neither: {', '.join(never) if never else 'none'}.

## By corridor and day

Sorted by speed change. MAE and threshold in km/h.

{t}"""
    (ROOT / "docs" / "car-free-day-screen.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
