import datetime as dt
import gzip

import pandas as pd

from model.carfree_screen import screen_corridor


def month(cf_speed):
    """Made-up month: 4 segments at 20 km/h with small day-to-day wiggle."""
    rows = []
    for d in range(1, 29):
        date = dt.date(2019, 2, d)
        for tid in range(4):
            for hour in range(6, 20):
                wiggle = ((d * 7 + tid * 3 + hour) % 5 - 2) * 0.2
                speed = cf_speed if date == dt.date(2019, 2, 7) else 20.0 + wiggle
                rows.append(("X", tid, date, hour, speed))
    df = pd.DataFrame(rows, columns=["corridor", "tid", "date", "hour", "speed_kmh"])
    from model.baseline import day_type
    df["day_type"] = [day_type(x) for x in df["date"]]
    return df


def test_big_change_is_flagged():
    r = screen_corridor(month(26.0), dt.date(2019, 2, 7))
    assert r["responded"] and r["normal_days"] == 19 and r["segments"] == 4
    assert abs(r["speed_change"] - 0.30) < 0.02


def test_ordinary_day_is_not_flagged():
    r = screen_corridor(month(20.1), dt.date(2019, 2, 7))
    assert not r["responded"]


def test_archiver_skips_repeated_snapshots(tmp_path):
    import importlib.util, pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "src" / "ingest" / "gtfs_rt_archiver.py"
    spec = importlib.util.spec_from_file_location("arch", p)
    arch = importlib.util.module_from_spec(spec); spec.loader.exec_module(arch)
    last = {}
    t = dt.datetime(2026, 12, 30, 9, 0, 0, tzinfo=dt.timezone.utc)
    assert arch.store("positions", b"abc", t, last, tmp_path)
    assert not arch.store("positions", b"abc", t + dt.timedelta(seconds=30), last, tmp_path)
    f = tmp_path / "positions" / "2026-12-30" / "090000Z.pb.gz"
    assert gzip.open(f).read() == b"abc"
