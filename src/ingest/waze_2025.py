"""Download the city's Waze-based hourly speeds for September 2025.

The Secretaría Distrital de Movilidad lists one layer, found on 2027-01-01:
Velocidades_Waze_Bogota_Septiembre_2025_promhab_WFL1, layer "Velocidades_mixtas".
One row per road stretch (tid) and hour of day, with a line geometry.

What is known and not known about it (see docs/data-audit.md):
- The source is Waze, not the Bitcarrier sensors used for 2019 to 2022.
- "promhab" in the name suggests a weekday average for the month; the service
  description says "para el 1 de septiembre de 2025". Which one it is has not
  been confirmed.
- No licence is stated on the service, so the download is not committed.

Output: data/raw/waze_2025/velocidades_mixtas.jsonl  (attributes + paths)
        data/raw/waze_2025/manifest.json

Run:  python3 src/ingest/waze_2025.py
"""
from __future__ import annotations

import datetime as dt
import json
import urllib.parse
import urllib.request
from pathlib import Path

SERVICE = "Velocidades_Waze_Bogota_Septiembre_2025_promhab_WFL1"
URL = f"https://services2.arcgis.com/NEwhEo9GGSHXcRXV/arcgis/rest/services/{SERVICE}/FeatureServer/0"
OUT = Path(__file__).resolve().parents[2] / "data" / "raw" / "waze_2025"
PAGE = 1000


def get(url: str, params: dict) -> dict:
    with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params), timeout=180) as r:
        d = json.load(r)
    if "error" in d:
        raise RuntimeError(d["error"])
    return d


def main() -> None:
    dest = OUT / "velocidades_mixtas.jsonl"
    if dest.exists():
        print(f"{dest} exists; delete it to download again")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    info = get(URL, {"f": "json"})
    rows, offset = [], 0
    while True:
        d = get(URL + "/query", {"where": "1=1", "outFields": "*", "outSR": 4326, "geometryPrecision": 5,
                                 "orderByFields": "OBJECTID", "resultOffset": offset,
                                 "resultRecordCount": PAGE, "f": "json"})
        feats = d.get("features", [])
        rows += [{**f["attributes"], "paths": (f.get("geometry") or {}).get("paths")} for f in feats]
        print(f"  {len(rows)} rows", flush=True)
        if len(feats) < PAGE and not d.get("exceededTransferLimit"):
            break
        offset += len(feats)
    dest.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    (OUT / "manifest.json").write_text(json.dumps({
        "downloaded_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "url": URL, "rows": len(rows), "licence": "not stated on the service",
        "service_description": info.get("description") or "", "fields": [f["name"] for f in info["fields"]],
    }, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
