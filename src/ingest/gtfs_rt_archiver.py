"""Archive TransMilenio GTFS Realtime snapshots.

The feed has no history, so data only exists from the day this runs.

Feeds (announced as open data on 2026-11-04; URLs are from third-party
projects, not from an official page; no licence found, so archives stay
git-ignored):

    https://gtfs.transmilenio.gov.co/positions.pb     every 30 s
    https://gtfs.transmilenio.gov.co/tripupdates.pb   every 5 min
    https://gtfs.transmilenio.gov.co/alerts.pb        every 1 min

Each snapshot is stored unparsed and gzipped:

    data/raw/gtfs_rt/<feed>/<YYYY-MM-DD>/<HHMMSS>Z.pb.gz
    data/raw/gtfs_rt/log.jsonl      one line per request (time, status, bytes)

A snapshot identical to the previous one for that feed is logged, not stored.
Requests are plain and identify themselves as a script. If the host refuses
them (HTTP 403), the archiver stops after a few tries and says so; it does
not disguise itself as a browser.

Run:   python3 src/ingest/gtfs_rt_archiver.py            # until stopped
       python3 src/ingest/gtfs_rt_archiver.py --once     # one round, then exit
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://gtfs.transmilenio.gov.co"
FEEDS = {"positions": 30, "tripupdates": 300, "alerts": 60}  # seconds between requests
OUT = Path(__file__).resolve().parents[2] / "data" / "raw" / "gtfs_rt"
MAX_REFUSALS = 3


def fetch(feed: str) -> tuple[int, bytes]:
    """(HTTP status, body). Status 0 means no response."""
    try:
        with urllib.request.urlopen(f"{BASE}/{feed}.pb", timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:  # noqa: BLE001
        return 0, b""


def store(feed: str, body: bytes, now: dt.datetime, last_hash: dict, out: Path = OUT) -> bool:
    """Write the snapshot unless it repeats the previous one. True if written."""
    digest = hashlib.sha256(body).hexdigest()
    if last_hash.get(feed) == digest:
        return False
    last_hash[feed] = digest
    folder = out / feed / now.strftime("%Y-%m-%d")
    folder.mkdir(parents=True, exist_ok=True)
    with gzip.open(folder / (now.strftime("%H%M%S") + "Z.pb.gz"), "wb") as fh:
        fh.write(body)
    return True


def log(entry: dict, out: Path = OUT) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with (out / "log.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="one request per feed, then exit")
    args = ap.parse_args()

    due = {f: 0.0 for f in FEEDS}
    last_hash: dict = {}
    refusals = 0
    while True:
        for feed, every in FEEDS.items():
            if time.monotonic() < due[feed]:
                continue
            due[feed] = time.monotonic() + every
            now = dt.datetime.now(dt.timezone.utc)
            status, body = fetch(feed)
            stored = status == 200 and bool(body) and store(feed, body, now, last_hash)
            log({"utc": now.isoformat(timespec="seconds"), "feed": feed, "status": status,
                 "bytes": len(body), "stored": stored})
            if status in (401, 403):
                refusals += 1
                if refusals >= MAX_REFUSALS:
                    print(f"The host refused {refusals} requests (HTTP {status}). Stopping. "
                          "Nothing was archived. See docs/data-audit.md, GTFS Realtime.",
                          file=sys.stderr)
                    return 2
            elif status == 200:
                refusals = 0
        if args.once:
            return 0
        time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
