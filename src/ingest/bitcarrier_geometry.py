"""Download the line shape of every Bitcarrier segment, for the city map.

Each speed row carries its segment's polyline. This asks for a handful of
15-minute bins from the two months holding car-free days and keeps one shape
per segment ID (TID), the first seen.

Output: data/raw/bitcarrier_geometry/segments.jsonl
        data/raw/bitcarrier_geometry/manifest.json

Run:  python3 src/ingest/bitcarrier_geometry.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = "https://services2.arcgis.com/NEwhEo9GGSHXcRXV/arcgis/rest/services"
OUT = Path(__file__).resolve().parents[2] / "data" / "raw" / "bitcarrier_geometry"
BINS = {
    "Velocidades_Bitcarrier_Febrero_2019": ["2019-02-06 08:00", "2019-02-06 14:00", "2019-02-13 10:00", "2019-02-20 17:00"],
    "Velocidades_Bitcarrier_Febrero_2020": ["2020-02-05 08:00", "2020-02-05 14:00", "2020-02-12 10:00", "2020-02-19 17:00"],
}


def fetch(service: str, start: str) -> list[dict]:
    t0 = dt.datetime.strptime(start, "%Y-%m-%d %H:%M")
    t1 = t0 + dt.timedelta(minutes=15)
    where = f"TYPE=1 AND INICIO>=timestamp '{t0}' AND INICIO<timestamp '{t1}'"
    url = f"{ROOT}/{service}/FeatureServer/0/query?" + urllib.parse.urlencode({
        "where": where, "outFields": "TID,NAME_FROM,NAME_TO,DISTANCE", "returnGeometry": "true",
        "outSR": "4326", "geometryPrecision": 5, "resultRecordCount": 2000, "f": "json"})
    with urllib.request.urlopen(url, timeout=120) as r:
        d = json.load(r)
    if "error" in d:
        raise RuntimeError(d["error"])
    if d.get("exceededTransferLimit"):
        raise RuntimeError(f"{service} {start}: more rows than one page")
    return d["features"]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    seen, queries = {}, []
    for service, starts in BINS.items():
        for start in starts:
            feats = fetch(service, start)
            queries.append({"service": service, "url": f"{ROOT}/{service}/FeatureServer/0",
                            "bin_start": start, "rows": len(feats)})
            for f in feats:
                a, g = f["attributes"], f.get("geometry") or {}
                if g.get("paths"):
                    seen.setdefault(a["TID"], {
                        "TID": a["TID"], "NAME_FROM": (a["NAME_FROM"] or "").strip(),
                        "NAME_TO": (a["NAME_TO"] or "").strip(), "DISTANCE": a["DISTANCE"],
                        "paths": g["paths"], "service": service})
            print(f"{service} {start}: {len(feats)} rows, {len(seen)} segments so far", flush=True)
    with (OUT / "segments.jsonl").open("w", encoding="utf-8") as fh:
        for tid in sorted(seen):
            fh.write(json.dumps(seen[tid], ensure_ascii=False) + "\n")
    (OUT / "manifest.json").write_text(json.dumps({
        "downloaded_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "note": "One polyline per TID, first seen, WGS84, 5 decimals.",
        "segments": len(seen), "queries": queries}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
