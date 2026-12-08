"""Tributary rule in domino/snap.py: a dam the NID places on a tributary of X must not snap onto X itself."""
import geopandas as gpd, pandas as pd
from shapely.geometry import LineString
from domino.snap import snap, tributary_of, same_river, norm_name


def test_parse_tributary():
    assert tributary_of("Tr-Saluda River") == "saluda river"
    assert tributary_of("trib to Titabawasee River") == "titabawasee river"
    assert tributary_of("Tributary to Parkers River") == "parkers river"
    assert tributary_of("Trinity River") == "" and tributary_of("Troublesome Creek") == "" and tributary_of(None) == ""


def test_same_river():
    assert same_river(tributary_of("trib to Titabawassee"), norm_name("Tittabawassee River"))
    assert not same_river(tributary_of("Tr-Bear Cr"), norm_name("Bear Branch"))
    assert same_river(tributary_of("Tr-Bear Cr"), norm_name("Bear Creek"))


def test_tributary_dam_skips_main_stem():
    # main stem "Saluda River" 100 m from the dam, an unnamed tributary 400 m away (lon/lat near 34N, 81W)
    fl = gpd.GeoDataFrame({"comid": [1, 2]}, geometry=[LineString([(-81.0, 34.0), (-81.0, 34.1)]),
                                                        LineString([(-80.9945, 34.0), (-80.9945, 34.1)])], crs=4269)
    net = pd.DataFrame({"comid": [1, 2], "totda_sqkm": [5000.0, 3.0], "gnis_name": ["Saluda River", None]})
    dams = pd.DataFrame({"dam_id": ["A", "B"], "lat": [34.05, 34.05], "lon": [-80.9989, -80.9989],
                         "da_sqmi": [None, None], "river": ["Tr-Saluda River", "Saluda River"]})
    s = snap(dams, fl, net).set_index("dam_id")
    assert s.loc["A", "comid"] == 2 and s.loc["A", "snap_note"].startswith("tributary")
    assert s.loc["B", "comid"] == 1
