import numpy as np

from model.uxsim_cl134 import JAM, THROUGH, W_SPEED, cap_for_speed, od_flows, queue_speed


def test_od_flows_offer_each_link_its_load():
    load = np.array([0.4, 0.3, 0.5, 0.45, 0.35, 0.6])
    offered = np.zeros(6)
    for o, d, flow in od_flows(load):
        assert flow >= 0
        offered[o:d] += flow
    assert np.allclose(offered, load)
    assert od_flows(load)[0] == (0, 6, THROUGH * 0.3)


def test_capacity_and_queue_speed_are_inverse():
    for v in (2.0, 4.0, 7.5):
        assert abs(queue_speed(cap_for_speed(v), 20.0) - v) < 1e-9
    # A bottleneck that does not bind leaves the free-flow speed.
    assert queue_speed(cap_for_speed(15.0), 10.0) == 10.0
    assert cap_for_speed(5.0) < JAM * W_SPEED
