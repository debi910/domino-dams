import pandas as pd
from domino.network import dam_links


def net():
    # 1 -> 2 -> 3 -> 4, each 10 km, velocity 1 fps
    rows = [(1, 2), (2, 3), (3, 4), (4, None)]
    return pd.DataFrame({"comid": [r[0] for r in rows], "dn_comid": pd.array([r[1] for r in rows], dtype="Int64"),
                         "length_km": 10.0, "v_ma_fps": 1.0})


def snapped(rows):
    return pd.DataFrame(rows, columns=["dam_id", "comid", "pos_frac"])


def test_walk_counts_partial_reaches():
    links, _ = dam_links(snapped([("A", 1, 0.5), ("B", 3, 0.2)]), net())
    assert list(zip(links.up_id, links.dn_id)) == [("A", "B")]
    assert abs(links.river_km[0] - (5 + 10 + 2)) < 1e-9


def test_same_reach_ordered_by_position_not_id():
    links, _ = dam_links(snapped([("Z", 2, 0.1), ("A", 2, 0.9)]), net())
    assert ("Z", "A") in set(zip(links.up_id, links.dn_id))
    assert links.loc[links.how == "same_reach", "river_km"].iloc[0] == 8.0


def test_cap_stops_the_walk():
    links, _ = dam_links(snapped([("A", 1, 0.0), ("B", 4, 0.5)]), net(), max_km=20)
    assert links.empty


def test_unsnapped_dams_are_ignored():
    s = snapped([("A", 1, 0.0), ("B", 2, 0.5)])
    s.loc[1, "comid"] = None
    links, _ = dam_links(s, net())
    assert links.empty
