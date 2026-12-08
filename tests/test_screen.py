import numpy as np
from domino.screen import screen_link, link_rng, froehlich_qp_cms

UP = {"release_af": 1000.0, "height_ft": 30.0, "embankment": "yes"}
DN = {"flood_room_af": 100.0, "max_discharge_cfs": 500.0}


def test_froehlich_matches_formula():
    assert abs(froehlich_qp_cms(1e6, 10.0) - 0.607 * 1e6 ** 0.295 * 10.0 ** 1.24) < 1e-9


def test_same_link_same_result_regardless_of_order():
    a = screen_link(UP, DN, 5.0, link_rng("u", "d"))
    b = screen_link(UP, DN, 5.0, link_rng("u", "d"))
    assert a == b


def test_missing_release_means_unknown_not_zero():
    r = screen_link({"release_af": None}, DN, 5.0, link_rng("u", "d"))
    assert r["vol_check"] == "unknown" and np.isnan(r["p_overwhelm"])


def test_non_embankment_has_no_froehlich_peak():
    r = screen_link({**UP, "embankment": "no"}, DN, 5.0, link_rng("u", "d"))
    assert r["peak_check"] == "not_applicable" and np.isnan(r["qp_up_cms"])
    assert r["vol_check"] == "exceeds"


def test_missing_flood_room_is_not_treated_as_zero():
    r = screen_link(UP, {"flood_room_af": None, "max_discharge_cfs": None}, 5.0, link_rng("u", "d"))
    assert r["vol_check"] == "unknown" and r["peak_check"] == "unknown"


def test_more_distance_never_raises_arriving_peak():
    near = screen_link(UP, DN, 1.0, link_rng("u", "d"))["q_arrive_cms"]
    far = screen_link(UP, DN, 50.0, link_rng("u", "d"))["q_arrive_cms"]
    assert far < near
