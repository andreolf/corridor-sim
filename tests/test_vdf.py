import numpy as np
import pandas as pd

from model.baseline import STRETCH_TIDS
from model.vdf import DIRECTION, N_TUNED, fit, predict, score, summary


def made_up_params():
    """Made-up parameters, used only to check the fit can recover them."""
    rng = np.random.default_rng(0)
    hours = np.arange(24)
    shape = 0.35 + 0.65 * np.exp(-((hours - 13) / 6.0) ** 2)
    d = {"northbound": shape / shape[18], "southbound": (shape ** 1.2) / (shape[18] ** 1.2)}
    return {
        "v0_kmh": {t: 40.0 + i for i, t in enumerate(STRETCH_TIDS)},
        "s": {t: float(rng.uniform(0.8, 1.1)) for t in STRETCH_TIDS},
        "d": {k: list(v) for k, v in d.items()},
    }


def test_fit_recovers_known_parameters():
    truth = made_up_params()
    prof = predict(truth).rename(columns={"speed_pred": "speed_median"})
    got = fit(prof, pd.Series(truth["v0_kmh"]))
    assert got["n_tuned"] == N_TUNED == 58
    assert got["rmse_on_profile_kmh"] < 1e-3
    for t in STRETCH_TIDS:
        assert abs(got["s"][t] - truth["s"][t]) < 0.01
    for a in ("northbound", "southbound"):
        assert got["d"][a][18] == 1.0
        assert np.allclose(got["d"][a][6:22], truth["d"][a][6:22], atol=0.02)


def test_less_demand_means_faster_never_above_free_flow():
    p = made_up_params()
    base, low = predict(p), predict(p, demand_multiplier=0.5)
    assert (low["speed_pred"] >= base["speed_pred"]).all()
    v0 = low["tid"].map(p["v0_kmh"])
    assert (low["speed_pred"] <= v0 + 1e-9).all()


def test_score_and_summary():
    obs = pd.DataFrame({
        "tid": [1, 1, 1], "tod_min": [0, 480, 495], "speed_kmh": [40.0, 20.0, 10.0],
    })
    pred = pd.DataFrame({"tid": [1, 1], "tod_min": [0, 480], "speed_pred": [36.0, 25.0]})
    e = score(obs, pred)
    assert len(e) == 2  # the bin with no prediction is dropped, not filled
    r = summary(e)
    assert r["mae"] == 4.5
    assert abs(r["mape"] - (0.10 + 0.25) / 2) < 1e-12
    assert r["mae_06_20"] == 5.0


def test_direction_covers_stretch():
    assert set(DIRECTION) == set(STRETCH_TIDS)


def test_grade_follows_the_plan():
    from model.evaluate import grade
    assert grade(2.5, 0.10, 2.4, 0.09) == "Pass"
    assert grade(2.9, 0.11, 2.4, 0.09) == "Marginal"   # ratio 1.21
    assert grade(3.1, 0.11, 2.4, 0.09) == "Fail"       # ratio 1.29
    assert grade(2.6, 0.13, 2.4, 0.09) == "Marginal"   # MAPE above 12%
    assert grade(3.4, 0.14, 3.2, 0.13) == "Pass"       # naive itself over: ratio decides


def test_hourly_multiplier_covers_restriction_hours_only():
    from model.perturbed import hourly_multiplier
    m = hourly_multiplier(0.74, 19)
    assert list(m[:5]) == [1.0] * 5
    assert list(m[5:20]) == [0.74] * 15
    assert list(m[20:]) == [1.0] * 4
    p = made_up_params()
    base, cut = predict(p), predict(p, m)
    night = base["tod_min"] < 300
    assert (cut.loc[night, "speed_pred"] == base.loc[night, "speed_pred"]).all()
    assert (cut.loc[base["tod_min"] == 720, "speed_pred"] > base.loc[base["tod_min"] == 720, "speed_pred"]).all()
