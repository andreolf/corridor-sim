"""Download small supporting layers from the SDM ArcGIS organisation, whole and untouched.

Writes data/raw/sdm/<name>.geojson (EPSG:4326) and data/raw/sdm/manifest.json.

Licence note: only some of these layers are catalogued on the open data hub with a
licence. See docs/data-audit.md before redistributing any of the files.

Usage:
    python src/ingest/sdm_layers.py
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ORG = "https://services2.arcgis.com/NEwhEo9GGSHXcRXV/arcgis/rest/services"
OUT = Path(__file__).resolve().parents[2] / "data" / "raw" / "sdm"

# (service name, layer id, where clause)
LAYERS = [
    ("Conteo_Vehiculos_CGT_Bogotá_D_C", 0, "1=1"),
    ("Volumen_promedio_hora_monitoreo_2024_V1", 0, "1=1"),
    ("volumenes_monitoreo_habil_sept_2025", 0, "1=1"),
    ("Velocidades_Waze_Bogota_Septiembre_2025_promhab_WFL1", 0, "UPPER(name) LIKE '%CARACAS%'"),
    ("Velocidades", 0, "UPPER(corredor) LIKE '%CARACAS%'"),
    ("Red_Semaforica_de_Bogota", 0, "1=1"),
    ("Desvìo_Metro_Vigentes", 4, "1=1"),
    ("Cierres_PMT_2022", 1, "1=1"),
]


def get(url: str, **params) -> dict:
    with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params), timeout=180) as r:
        d = json.load(r)
    if "error" in d:
        raise RuntimeError(d["error"])
    return d


def download(service: str, layer: int, where: str) -> dict:
    url = f"{ORG}/{urllib.parse.quote(service)}/FeatureServer/{layer}"
    feats, offset = [], 0
    while True:
        d = get(
            url + "/query",
            where=where,
            outFields="*",
            outSR=4326,
            f="geojson",
            resultOffset=offset,
            resultRecordCount=1000,
        )
        page = d.get("features", [])
        feats += page
        offset += len(page)
        if not page or not (d.get("exceededTransferLimit") or d.get("properties", {}).get("exceededTransferLimit")):
            break
    expected = get(url + "/query", where=where, returnCountOnly="true", f="json")["count"]
    if len(feats) != expected:
        raise RuntimeError(f"{service}: got {len(feats)}, server reports {expected}")
    (OUT / f"{service}.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False)
    )
    return {
        "url": url,
        "where": where,
        "features": len(feats),
        "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for service, layer, where in LAYERS:
        try:
            manifest[service] = download(service, layer, where)
        except Exception as e:  # noqa: BLE001 - record the failure, keep going
            manifest[service] = {"error": str(e)}
        print(service, manifest[service])
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
