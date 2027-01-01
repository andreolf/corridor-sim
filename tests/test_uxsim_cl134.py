import numpy as np
import pandas as pd

from model.uxsim_cl134 import (DIRECTIONS, JAM, THROUGH, W_SPEED, cap_for_speed, curve_speed,
                               fit, od_flows, simulate)


def test_od_flows_offer_each_link_its_load():
    load = np.array([0.4, 0.3, 0.5, 0.45, 0.35, 0.6])
    offered = np.zeros(6)
    for o, d, flow in od_flows(load):
        assert flow >= 0
        offered[o:d] += flow
    assert np.allclose(offered, load)
    assert od_flows(load)[0] == (0, 6, THROUGH * 0.3)


def test_link_capacity_rises_with_speed_and_stays_below_the_limit():
    caps = [cap_for_speed(v) for v in (2.0, 4.0, 7.5, 15.0)]
    assert caps == sorted(caps)
    assert caps[-1] < JAM * W_SPEED


def _profile():
    """A made-up speed profile with a morning and an evening dip (test input only)."""
    hours = np.arange(24)
    rows = {}
    for tids in DIRECTIONS.values():
        for k, t in enumerate(tids):
            am = 12 * np.exp(-((hours - 8) / 2.0) ** 2) * (1 + 0.2 * k)
            pm = 10 * np.exp(-((hours - 17) / 2.0) ** 2) * (1.5 - 0.2 * k)
            rows[t] = 35 - am - pm
    p = pd.DataFrame(rows).T
    p.index.name, p.columns.name = "tid", "hour"
    return p


def test_curve_follows_the_profile_and_speeds_up_when_demand_is_cut():
    profile = _profile()
    params = fit(profile)
    normal = curve_speed(params)
    assert float((normal - profile)[list(range(6, 20))].abs().stack().mean()) < 1.5
    mult = np.ones(24)
    mult[5:19] = 0.74
    cut = curve_speed(params, mult)
    assert (cut[list(range(5, 19))] >= normal[list(range(5, 19))] - 1e-9).all().all()
    assert np.allclose(cut[[0, 1, 2, 3, 4, 19, 20, 21, 22, 23]], normal[[0, 1, 2, 3, 4, 19, 20, 21, 22, 23]])


def test_simulation_reproduces_the_curve_speeds():
    params = fit(_profile())
    lengths = {t: 600.0 for tids in DIRECTIONS.values() for t in tids}
    sim, _ = simulate(params, lengths)
    gap = (sim - curve_speed(params))[list(range(6, 20))].abs().stack().mean()
    assert gap < 1.5


def test_retest_verdict_follows_the_plan():
    from model.cl134_retest import verdict
    assert verdict(2.6, 11.0, 2.4, 10.0) == ("Pass", False)
    assert verdict(2.9, 14.0, 2.4, 10.0) == ("Marginal", False)
    assert verdict(3.1, 14.0, 2.4, 10.0) == ("Fail", False)
    # Naive above 12%: drift, so the ratio alone decides.
    assert verdict(2.6, 16.0, 2.4, 14.0) == ("Pass", True)
    assert verdict(2.9, 16.0, 2.4, 14.0) == ("Marginal", True)


def test_unusual_day_verdict_follows_the_plan():
    from model.cl134_unusual import overall, verdict
    assert verdict(4.0, 5.0) == "Pass"
    assert verdict(4.1, 5.0) == "Fail"
    assert overall([0.6, 1.0, 0.5, 0.7]).startswith("3 of 4 pass: the model responds")
    assert overall([0.6, 1.0, 0.9, 0.7]).startswith("2 of 4 pass: mixed")
    assert overall([0.9, 1.0, 0.9, 0.7]).startswith("1 of 4 pass: the model does not")


def test_citywide_model_is_the_profile_when_demand_is_unchanged():
    from model.citywide import predict, verdict
    profile = pd.DataFrame([[30.0, 20.0, 10.0], [40.0, 40.0, 25.0]], index=[1, 2], columns=[6, 7, 8])
    assert np.allclose(predict(profile, 1.0, [6, 7, 8]), profile)
    faster = predict(profile, 0.74, [7, 8])
    assert (faster[[7, 8]] >= profile[[7, 8]]).all().all() and (faster[6] == profile[6]).all()
    assert (faster.max(axis=1) <= profile.max(axis=1) + 1e-9).all()
    assert verdict([0.6, 0.7]) == "Pass" and verdict([0.6, 0.9]) == "Partly" and verdict([0.9, 1.1]) == "No"


def test_scorecard_uses_the_rest_of_the_city_as_control():
    from model.scorecard import score
    scenario = pd.DataFrame({"tid": [1], "hour": [8], "base_kmh": [20.0], "low_kmh": [20.5],
                             "central_kmh": [21.0], "high_kmh": [22.0]})
    base = pd.DataFrame({"tid": [1, 2], "hour": [8, 8], "base_kmh": [20.0, 30.0]})
    after = pd.DataFrame({"tid": [1, 2], "hour": [8, 8], "after_kmh": [19.9, 29.0]})  # city slowed by 1
    r = score(scenario, base, after)
    assert abs(r["measured_effect"] - 0.9) < 1e-9
    assert r["closest"] == "central"
