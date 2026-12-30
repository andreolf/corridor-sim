"""Typical-weekday speed profile per segment (task 2). Exploratory.

Reads the raw Bitcarrier downloads in data/raw/bitcarrier/, writes

  data/processed/bitcarrier_caracas_2019.parquet   cleaned 15-minute speeds
  data/processed/baseline_profile.parquet          median by segment and time of day
  figures/baseline_profile.png                     the plot

The profile is also the naive predictor used later for validation:
`weekday_profile(obs, dates=...)` rebuilds it from any subset of days.

Run:  uv run python src/model/baseline.py
"""
from __future__ import annotations

import datetime as dt
import glob
import re
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bitcarrier"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"

# Baseline window chosen in docs/data-audit.md.
START, END = dt.date(2019, 2, 1), dt.date(2019, 10, 31)

MONTHS_ES = {
    "Enero": 1, "Febrero": 2, "Marzo": 3, "Abril": 4, "Mayo": 5, "Junio": 6,
    "Julio": 7, "Agosto": 8, "Septiembre": 9, "Octubre": 10, "Noviembre": 11,
    "Diciembre": 12,
}

# Colombian public holidays inside the window (Ley 51 de 1983, 2019 calendar).
HOLIDAYS = {
    dt.date(2019, 3, 25), dt.date(2019, 4, 18), dt.date(2019, 4, 19),
    dt.date(2019, 5, 1), dt.date(2019, 6, 3), dt.date(2019, 6, 24),
    dt.date(2019, 7, 1), dt.date(2019, 8, 7), dt.date(2019, 8, 19),
    dt.date(2019, 10, 14),
}
# Perturbed days: kept out of the profile, to be held out in validation.
PERTURBED = {dt.date(2019, 2, 7): "car_free_day", dt.date(2020, 2, 6): "car_free_day"}

# Calle 32 to Calle 63, in travel order. (TID, from, to)
STRETCH = {
    "northbound": [
        (1000250, "CL32", "CL34"), (1000248, "CL34", "CL39"),
        (1000264, "CL40A", "CL45"), (1000266, "CL45", "CL53"),
        (1000268, "CL53", "CL57"), (1001305, "CL57", "CL63"),
    ],
    "southbound": [
        (1000269, "CL63", "CL57"), (1001304, "CL57", "CL53"),
        (1000267, "CL53", "CL45"), (1000265, "CL45", "CL40A"),
        (1000247, "CL39", "CL34"), (1000249, "CL34", "CL32"),
    ],
}
STRETCH_TIDS = [t for segs in STRETCH.values() for t, _, _ in segs]


def file_month(path: str) -> tuple[int, int]:
    """(year, month) a raw file claims to hold, from its name."""
    m = re.search(r"_([A-Za-z]+)_(\d{4})\.jsonl$", path)
    return int(m.group(2)), MONTHS_ES[m.group(1)]


def raw_files(start: dt.date = START, end: dt.date = END) -> list[str]:
    """Raw monthly files whose named month falls in the window.

    Only these files are read. A file from outside the window that happens to
    contain window dates is ignored; none is known to.
    """
    out = []
    for f in sorted(glob.glob(str(RAW / "*.jsonl"))):
        y, m = file_month(f)
        if (start.year, start.month) <= (y, m) <= (end.year, end.month):
            out.append(f)
    return out


def clean(raw: pd.DataFrame, start: dt.date = START, end: dt.date = END) -> pd.DataFrame:
    """Raw rows -> one speed per (segment, 15-minute bin).

    `raw` needs columns TID, INICIO (ms; Bogotá wall-clock stored as UTC),
    VEL_PROMEDIO, DISTANCE, TYPE, NAME_TO, OBJECTID, file_year, file_month.

    Rules, none of which fills a gap:
    - keep TYPE 1 (segments), drop corridor aggregates;
    - keep rows by their own timestamp, not by the file they came in
      (the "June 2019" file is half June 2020; July 2019 spills into August);
    - drop null or non-positive speeds;
    - where a (segment, bin) appears more than once, prefer the row from the
      file named for that month, then the lowest OBJECTID.
    """
    df = raw[raw["TYPE"] == 1].copy()
    df["ts"] = pd.to_datetime(df["INICIO"], unit="ms")
    df["date"] = df["ts"].dt.date
    df = df[(df["date"] >= start) & (df["date"] <= end)]
    df = df[df["VEL_PROMEDIO"].notna() & (df["VEL_PROMEDIO"] > 0)]
    own_file = (df["file_year"] == df["ts"].dt.year) & (df["file_month"] == df["ts"].dt.month)
    df["_other_file"] = ~own_file
    df = df.sort_values(["TID", "ts", "_other_file", "OBJECTID"]).drop_duplicates(["TID", "ts"])

    parts = df["NAME_TO"].str.split(";", n=1, expand=True)
    out = pd.DataFrame({
        "tid": df["TID"].astype("int64"),
        "seg_from": parts[0],
        "seg_to": parts[1],
        "length_m": df["DISTANCE"].astype("int64"),
        "ts": df["ts"],
        "date": df["date"],
        "tod_min": (df["ts"].dt.hour * 60 + df["ts"].dt.minute).astype("int16"),
        "speed_kmh": df["VEL_PROMEDIO"].astype("float64"),
    })
    out["day_type"] = [day_type(d) for d in out["date"]]
    return out.reset_index(drop=True)


def day_type(d: dt.date) -> str:
    if d in PERTURBED:
        return PERTURBED[d]
    if d in HOLIDAYS:
        return "holiday"
    return "weekday" if d.weekday() < 5 else "weekend"


def load_raw(files: list[str]) -> pd.DataFrame:
    frames = []
    con = duckdb.connect()
    for f in files:
        y, m = file_month(f)
        df = con.execute(
            "select OBJECTID, TID, INICIO, VEL_PROMEDIO, DISTANCE, TYPE, NAME_TO "
            "from read_json(?, format='newline_delimited')", [f],
        ).df()
        df["file_year"], df["file_month"] = y, m
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def weekday_profile(obs: pd.DataFrame, dates=None) -> pd.DataFrame:
    """Median speed by segment and 15-minute time of day over normal weekdays.

    `dates` restricts the days used (for a train / held-out split). Bins with
    no observation are absent from the result; nothing is interpolated.
    """
    d = obs[obs["day_type"] == "weekday"]
    if dates is not None:
        d = d[d["date"].isin(set(dates))]
    g = d.groupby(["tid", "seg_from", "seg_to", "length_m", "tod_min"])["speed_kmh"]
    prof = g.agg(
        speed_median="median",
        speed_p25=lambda s: s.quantile(0.25),
        speed_p75=lambda s: s.quantile(0.75),
        n_days="count",
    ).reset_index()
    return prof


def plot_profile(prof: pd.DataFrame, n_weekdays: int, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, grid, blue = "#191919", "#666666", "#e6e6e6", "#257de0"
    # Rows run north (top) to south (bottom) in both columns.
    rows = {
        "northbound": list(reversed(STRETCH["northbound"])),
        "southbound": STRETCH["southbound"],
    }
    fig, axes = plt.subplots(6, 2, figsize=(11, 12), sharex=True, sharey=True)
    for col, (direction, segs) in enumerate(rows.items()):
        for row, (tid, a, b) in enumerate(segs):
            ax = axes[row, col]
            p = prof[prof["tid"] == tid].sort_values("tod_min")
            # Reindex to all 96 bins so a missing bin shows as a break.
            p = p.set_index("tod_min").reindex(range(0, 1440, 15))
            h = p.index / 60
            ax.fill_between(h, p["speed_p25"], p["speed_p75"], color=blue, alpha=0.2, lw=0)
            ax.plot(h, p["speed_median"], color=blue, lw=2)
            length = int(p["length_m"].dropna().iloc[0])
            ax.set_title(f"{a} → {b}  ·  {length} m", loc="left", fontsize=10, color=ink)
            ax.grid(True, color=grid, lw=0.8)
            ax.set_axisbelow(True)
            for s in ax.spines.values():
                s.set_visible(False)
            ax.tick_params(colors=muted, length=0, labelsize=9)
        axes[0, col].annotate(
            direction.capitalize(), xy=(0, 1.28), xycoords="axes fraction",
            fontsize=12, fontweight="bold", color=ink,
        )
    axes[0, 0].set_xlim(0, 24)
    axes[0, 0].set_xticks(range(0, 25, 3))
    axes[0, 0].set_ylim(0, None)
    for ax in axes[-1]:
        ax.set_xlabel("Hour of day", color=muted, fontsize=9)
    for ax in axes[:, 0]:
        ax.set_ylabel("km/h", color=muted, fontsize=9)
    fig.suptitle(
        "Av. Caracas, Calle 32–63: typical weekday speed by segment (exploratory)",
        x=0.06, ha="left", fontsize=14, fontweight="bold", color=ink,
    )
    fig.text(
        0.06, 0.955,
        f"Line: median of 15-minute speeds. Band: 25th–75th percentile. "
        f"{n_weekdays} weekdays, {START:%b}–{END:%b %Y}, holidays and the car-free day excluded.\n"
        "Rows run north (top) to south (bottom). Source: SDM Bogotá, Bitcarrier speeds, CC-BY-4.0.",
        fontsize=9, color=muted, va="top",
    )
    fig.tight_layout(rect=(0.04, 0, 1, 0.94))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def main() -> None:
    files = raw_files()
    if not files:
        raise SystemExit(f"No raw files in {RAW}. Run src/ingest/bitcarrier.py first.")
    obs = clean(load_raw(files))
    PROCESSED.mkdir(parents=True, exist_ok=True)
    obs.to_parquet(PROCESSED / "bitcarrier_caracas_2019.parquet", index=False)

    stretch = obs[obs["tid"].isin(STRETCH_TIDS)]
    prof = weekday_profile(stretch)
    direction = {t: d for d, segs in STRETCH.items() for t, _, _ in segs}
    prof.insert(1, "direction", prof["tid"].map(direction))
    prof.to_parquet(PROCESSED / "baseline_profile.parquet", index=False)

    n_weekdays = stretch.loc[stretch["day_type"] == "weekday", "date"].nunique()
    plot_profile(prof, n_weekdays, FIGURES / "baseline_profile.png")

    print(f"files read: {len(files)}; cleaned rows: {len(obs):,}; stretch rows: {len(stretch):,}")
    print(f"weekdays in profile: {n_weekdays}")
    print(f"profile bins: {len(prof)} of {len(STRETCH_TIDS) * 96}")


if __name__ == "__main__":
    main()
