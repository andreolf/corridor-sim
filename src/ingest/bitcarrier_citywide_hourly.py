"""Download city-wide daytime hourly mean speeds, one file per day.

Used for the car-free-day screen across corridors. The full city-wide
15-minute data is about 1.9 million rows a month, so this asks the server
for the mean of VEL_PROMEDIO per segment (TID) and hour instead, for hours
06 to 19, segments only (TYPE = 1).

These files are server-side aggregates, not raw rows. The exact query is in
the manifest.

Output: data/raw/bitcarrier_citywide_hourly/<service>/<YYYY-MM-DD>.jsonl
        data/raw/bitcarrier_citywide_hourly/manifest.json

Run:  python3 src/ingest/bitcarrier_citywide_hourly.py
"""
from __future__ import annotations

import calendar
import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = "https://services2.arcgis.com/NEwhEo9GGSHXcRXV/arcgis/rest/services"
OUT = Path(__file__).resolve().parents[2] / "data" / "raw" / "bitcarrier_citywide_hourly"

# service name -> (year, month). February 2019 and 2020 hold car-free days;
# the other three were added for Phase 2 (docs/phase2-plan.md).
SERVICES = {
    "Velocidades_Bitcarrier_Febrero_2019": (2019, 2),
    "Velocidades_Bitcarrier_Febrero_2020": (2020, 2),
    "Velocidades_Bitcarrier_Marzo_2019": (2019, 3),
    "Velocidades_Bitcarrier_Marzo_2020": (2020, 3),
    "Velocidades_Bitcarrier_Septiembre_2022": (2022, 9),
    # One February per year for the year-by-year view on the site. The 2021
    # service name is misspelled at the source.
    "Velocidades_Bitcarrer_Febrero_2021": (2021, 2),
    "Velocidades_Bitcarrier_Febrero_2022": (2022, 2),
}
STATS = json.dumps([
    {"statisticType": "avg", "onStatisticField": "VEL_PROMEDIO", "outStatisticFieldName": "speed_mean"},
    {"statisticType": "count", "onStatisticField": "VEL_PROMEDIO", "outStatisticFieldName": "n_bins"},
])
GROUP = "TID,HORA,NAME_FROM,NAME_TO,DISTANCE"
PAGE = 2000


def get(url: str, params: dict, tries: int = 5) -> dict:
    full = url + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(full, timeout=120) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(d["error"])
            return d
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"  retry {i + 1}: {e}", flush=True)
            time.sleep(5 * (i + 1))


def where_for(day: dt.date) -> str:
    nxt = day + dt.timedelta(days=1)
    return (f"TYPE=1 AND HORA>=6 AND HORA<20 AND INICIO>=timestamp '{day} 00:00:00' "
            f"AND INICIO<timestamp '{nxt} 00:00:00'")


def fetch_day(service: str, day: dt.date) -> int:
    dest = OUT / service / f"{day}.jsonl"
    if dest.exists():
        return sum(1 for _ in dest.open())
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"{ROOT}/{service}/FeatureServer/0/query"
    rows, offset = [], 0
    while True:
        d = get(url, {
            "where": where_for(day), "outStatistics": STATS,
            "groupByFieldsForStatistics": GROUP, "orderByFields": "TID,HORA",
            "resultOffset": offset, "resultRecordCount": PAGE, "f": "json",
        })
        feats = d.get("features", [])
        rows += [dict(f["attributes"], date=str(day)) for f in feats]
        if not d.get("exceededTransferLimit") or not feats:
            break
        offset += len(feats)
    part = dest.with_suffix(".jsonl.part")
    with part.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    part.rename(dest)
    print(f"{service} {day}: {len(rows)} rows", flush=True)
    return len(rows)


def main() -> None:
    jobs = []
    for service, (y, m) in SERVICES.items():
        for d in range(1, calendar.monthrange(y, m)[1] + 1):
            jobs.append((service, dt.date(y, m, d)))
    with ThreadPoolExecutor(max_workers=4) as ex:
        counts = list(ex.map(lambda j: fetch_day(*j), jobs))
    manifest = {
        "downloaded_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "note": "Server-side aggregates: mean VEL_PROMEDIO per TID and hour, hours 06-19, TYPE=1.",
        "outStatistics": json.loads(STATS),
        "groupByFieldsForStatistics": GROUP,
        "where_example": where_for(dt.date(2019, 2, 7)),
        "files": [
            {"service": s, "url": f"{ROOT}/{s}/FeatureServer/0", "date": str(d), "rows": n}
            for (s, d), n in zip(jobs, counts)
        ],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"done: {len(jobs)} days, {sum(counts)} rows", flush=True)


if __name__ == "__main__":
    sys.exit(main())
