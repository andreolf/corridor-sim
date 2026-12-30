import datetime as dt

import pandas as pd

from model.baseline import clean, day_type, file_month, weekday_profile


def ms(s: str) -> int:
    return int(pd.Timestamp(s).value // 1_000_000)


def row(ts, speed, oid=1, tid=1, fy=2019, fm=None, type_=1):
    t = pd.Timestamp(ts)
    return {
        "OBJECTID": oid, "TID": tid, "INICIO": ms(ts), "VEL_PROMEDIO": speed,
        "DISTANCE": 500, "TYPE": type_, "NAME_TO": "CL32;CL34",
        "file_year": fy, "file_month": fm or t.month,
    }


def test_file_month():
    assert file_month("x/Velocidades_Bitcarrier_Febrero_2019.jsonl") == (2019, 2)
    assert file_month("x/Velocidades_Bitcarrer_Noviembre_2021.jsonl") == (2021, 11)


def test_day_types():
    assert day_type(dt.date(2019, 2, 6)) == "weekday"
    assert day_type(dt.date(2019, 2, 7)) == "car_free_day"
    assert day_type(dt.date(2019, 2, 9)) == "weekend"
    assert day_type(dt.date(2019, 3, 25)) == "holiday"


def test_clean_drops_out_of_window_and_bad_rows():
    raw = pd.DataFrame([
        row("2019-06-04 08:00", 20.0),
        row("2020-06-16 08:00", 40.0, fm=6),      # 2020 rows inside the "June 2019" file
        row("2019-06-04 08:15", 0.0),             # non-positive speed
        row("2019-06-04 08:30", None),            # null speed
        row("2019-06-04 08:45", 25.0, type_=0),   # corridor aggregate
    ])
    out = clean(raw)
    assert len(out) == 1
    assert out.loc[0, "speed_kmh"] == 20.0
    assert out.loc[0, "tod_min"] == 480
    assert (out.loc[0, "seg_from"], out.loc[0, "seg_to"]) == ("CL32", "CL34")


def test_clean_prefers_the_file_named_for_the_month():
    raw = pd.DataFrame([
        row("2019-08-05 08:00", 11.0, oid=1, fm=7),  # August row in the July file
        row("2019-08-05 08:00", 12.0, oid=9, fm=8),
        row("2019-08-05 08:00", 12.0, oid=10, fm=8),  # exact duplicate
    ])
    out = clean(raw)
    assert len(out) == 1
    assert out.loc[0, "speed_kmh"] == 12.0


def test_profile_is_median_of_normal_weekdays_only():
    raw = pd.DataFrame([
        row("2019-02-04 08:00", 10.0),  # Monday
        row("2019-02-05 08:00", 20.0),
        row("2019-02-06 08:00", 60.0),
        row("2019-02-07 08:00", 99.0),  # car-free day
        row("2019-02-09 08:00", 99.0),  # Saturday
        row("2019-03-25 08:00", 99.0),  # holiday
    ])
    obs = clean(raw)
    prof = weekday_profile(obs)
    assert len(prof) == 1
    assert prof.loc[0, "speed_median"] == 20.0
    assert prof.loc[0, "n_days"] == 3

    sub = weekday_profile(obs, dates=[dt.date(2019, 2, 4), dt.date(2019, 2, 5)])
    assert sub.loc[0, "speed_median"] == 15.0
    assert sub.loc[0, "n_days"] == 2


def test_profile_does_not_fill_missing_bins():
    raw = pd.DataFrame([row("2019-02-04 08:00", 10.0), row("2019-02-04 08:30", 12.0)])
    prof = weekday_profile(clean(raw))
    assert sorted(prof["tod_min"]) == [480, 510]
