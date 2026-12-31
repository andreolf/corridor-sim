"""Download Bitcarrier speed records for one corridor from the SDM ArcGIS services.

Source: Secretaría Distrital de Movilidad de Bogotá, "Velocidades Bitcarrier <Mes> <Año>"
(one hosted FeatureServer per month, catalogued at https://datos.movilidadbogota.gov.co,
licence CC-BY-4.0 according to the catalogue entries).

Writes, untouched, to data/raw/bitcarrier/:
  <service>.jsonl        one JSON object per record (attributes only), as returned
  <service>.geojson      one feature per segment (TID) with geometry
  manifest.json          service URL, row counts, download timestamp per service

Standard library only, so it runs before the environment exists.

Usage:
    python src/ingest/bitcarrier.py                 # all months, Av. Caracas
    python src/ingest/bitcarrier.py --months Febrero_2019 Octubre_2022
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ORG = "https://services2.arcgis.com/NEwhEo9GGSHXcRXV/arcgis/rest/services"
OUT = Path(__file__).resolve().parents[2] / "data" / "raw" / "bitcarrier"
# Segment names as they appear in NAME_FROM. Both spellings occur in the source.
CORRIDOR_WHERE = "NAME_FROM IN ('AV.CARACAS','CARACAS')"
PAGE = 2000


def get(url: str, retries: int = 5, **params) -> dict:
    params["f"] = "json"
    full = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(full, timeout=120) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(d["error"])
            return d
        except Exception as e:  # noqa: BLE001 - retry any transport or server error
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))
            print(f"  retry {attempt + 1}: {e}", file=sys.stderr)
    raise AssertionError("unreachable")


def list_services() -> list[str]:
    d = get(ORG)
    return sorted(s["name"] for s in d["services"] if "itcarr" in s["name"])


def download(service: str, where: str) -> dict:
    layer = f"{ORG}/{urllib.parse.quote(service)}/FeatureServer/0"
    out = OUT / f"{service}.jsonl"
    total = get(layer + "/query", where=where, returnCountOnly="true")["count"]
    if out.exists() and sum(1 for _ in out.open()) == total:
        return {"service": service, "url": layer, "rows": total, "skipped": True}

    rows = 0
    tmp = out.with_suffix(".jsonl.part")
    with tmp.open("w") as f:
        offset = 0
        while True:
            d = get(
                layer + "/query",
                where=where,
                outFields="*",
                returnGeometry="false",
                orderByFields="OBJECTID",
                resultOffset=offset,
                resultRecordCount=PAGE,
            )
            feats = d.get("features", [])
            for ft in feats:
                f.write(json.dumps(ft["attributes"], ensure_ascii=False) + "\n")
            rows += len(feats)
            offset += len(feats)
            if not feats or not d.get("exceededTransferLimit"):
                break
    if rows != total:
        raise RuntimeError(f"{service}: got {rows} rows, server reports {total}")
    tmp.rename(out)

    # One geometry per segment: take the first record of each TID.
    tids = get(
        layer + "/query",
        where=where,
        outFields="TID",
        returnDistinctValues="true",
        returnGeometry="false",
    )
    features = []
    for ft in tids.get("features", []):
        tid = ft["attributes"]["TID"]
        g = get(
            layer + "/query",
            where=f"TID = {tid}",
            outFields="TID,NAME_FROM,NAME_TO,DISTANCE,TYPE",
            outSR=4326,
            resultRecordCount=1,
        )
        if g.get("features"):
            one = g["features"][0]
            paths = (one.get("geometry") or {}).get("paths")
            features.append(
                {
                    "type": "Feature",
                    "properties": one["attributes"],
                    "geometry": {"type": "MultiLineString", "coordinates": paths} if paths else None,
                }
            )
    (OUT / f"{service}.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False)
    )
    return {
        "service": service,
        "url": layer,
        "rows": rows,
        "segments": len(features),
        "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--months", nargs="*", help="e.g. Febrero_2019 (default: all)")
    ap.add_argument("--where", default=CORRIDOR_WHERE)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", help="output folder (default: data/raw/bitcarrier)")
    a = ap.parse_args()
    if a.out:
        global OUT
        OUT = Path(a.out).resolve()

    OUT.mkdir(parents=True, exist_ok=True)
    services = list_services()
    if a.months:
        services = [s for s in services if any(s.endswith(m) for m in a.months)]
    print(f"{len(services)} monthly services")

    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    with ThreadPoolExecutor(a.workers) as pool:
        for res in pool.map(lambda s: _safe(s, a.where), services):
            print(res)
            if "error" not in res and not res.get("skipped"):
                manifest[res["service"]] = res
            elif "error" in res:
                manifest[res["service"]] = res
            manifest_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))


def _safe(service: str, where: str) -> dict:
    try:
        return download(service, where)
    except Exception as e:  # noqa: BLE001 - record the failure, keep going
        return {"service": service, "error": str(e)}


if __name__ == "__main__":
    main()
