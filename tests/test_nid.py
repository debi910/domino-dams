import gzip
from domino import nid

HDR = ('"Dam Name","NID ID","State or Federal Agency ID","Latitude","Longitude","State","Hazard Potential Classification",'
       '"NID Storage (Acre-Ft)","Max Storage (Acre-Ft)","Normal Storage (Acre-Ft)","Surface Area (Acres)",'
       '"Hydraulic Height (Ft)","NID Height (Ft)","Dam Height (Ft)","Primary Dam Type","Dam Types","Is Associated Structure?"')


def write(tmp_path, rows):
    p = tmp_path / "nid.csv.gz"
    p.write_bytes(gzip.compress(("Data Last Updated:,2026-12-3\n" + HDR + "\n" + "\n".join(rows) + "\n").encode()))
    return p


def test_height_filled_row_by_row_and_dedupe(tmp_path):
    p = write(tmp_path, [
        '"A","X1","","34","-81","South Carolina","High","100","100","50","10","","25","26","Earth","Earth","No"',
        '"A dike","X1","","34","-81","South Carolina","High","100","100","50","10","","","","Earth","Earth","Yes"',
        '"B","X2","","34","-81","South Carolina","low","300","300","300","20","12","15","15","Gravity","Gravity","No"',
    ])
    d = nid.load(p).set_index("dam_id")
    assert len(d) == 2
    assert d.loc["X1", "height_ft"] == 25 and d.loc["X1", "height_source"] == "nid_height"
    assert d.loc["X2", "height_ft"] == 12 and d.loc["X2", "embankment"] == "no"
    assert d.loc["X2", "hazard"] == "Low"


def test_flood_room_artefacts_are_missing(tmp_path):
    p = write(tmp_path, [
        '"Eq","E1","","34","-81","Michigan","High","500","500","500","100","10","10","10","Earth","Earth","No"',
        '"Thin","E2","","34","-81","Michigan","High","510","510","500","100","10","10","10","Earth","Earth","No"',
        '"Ok","E3","","34","-81","Michigan","High","600","600","500","100","10","10","10","Earth","Earth","No"',
    ])
    d = nid.load(p).set_index("dam_id")
    assert d.loc["E1", "flood_room_note"] == "max equals normal" and d.loc["E1", "flood_room_af"] != d.loc["E1", "flood_room_af"]
    assert d.loc["E2", "flood_room_note"].startswith("under")
    assert d.loc["E3", "flood_room_af"] == 100
