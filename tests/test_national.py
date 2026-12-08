import pandas as pd, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pipeline"))
import build_national


def test_regions_join_through_hydroseq(tmp_path):
    # region A's outlet points (by hydroseq) at a line that lives in region B
    a = pd.DataFrame({"comid": [1], "hydroseq": [10], "dn_hydroseq": [20], "dn_comid": pd.array([None], dtype="Int64"), "vpu": "A"})
    b = pd.DataFrame({"comid": [2], "hydroseq": [20], "dn_hydroseq": [0], "dn_comid": pd.array([None], dtype="Int64"), "vpu": "B"})
    old = build_national.VPUS
    build_national.VPUS = ["A", "B"]
    try:
        a.to_parquet(tmp_path / "A_network.parquet"); b.to_parquet(tmp_path / "B_network.parquet")
        net, info = build_national.national_network(tmp_path)
    finally:
        build_national.VPUS = old
    assert int(net.set_index("comid").loc[1, "dn_comid"]) == 2
    assert info["duplicate_hydroseq"] == 0
