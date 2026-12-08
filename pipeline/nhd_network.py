"""Build a compact river-network table from NHDPlus V2.1 for one Vector Processing Unit (VPU).

Input: an extracted NHDPlusV21 VPU folder (NHDPlusAttributes, EROMExtension, NHDSnapshot),
downloaded from the EPA public bucket s3://dmap-data-commons-ow/NHDPlusV21/Data/ (see fetch_nhd.sh).

Output (data/nhd/<vpu>_network.parquet): one row per flowline with
  comid, dn_comid (main-path downstream flowline), length_km, totda_sqkm (total upstream drainage),
  q_ma_cfs (EROM mean-annual flow, gage-adjusted), v_ma_fps (mean-annual velocity),
  hydroseq, dn_hydroseq, stream_order, gnis_name, wb_comid (waterbody the line runs through).
And data/nhd/<vpu>_flowlines.parquet: GeoParquet of the line geometries, used for snapping dams.

Code computes; nothing here is estimated or filled in. Missing values stay null.
"""
import sys, pathlib
import pandas as pd
import geopandas as gpd
from dbfread import DBF


def dbf(path, cols):
    df = pd.DataFrame(iter(DBF(str(path), load=False)))
    low = {c.lower(): c for c in df.columns}  # some VPUs use different case
    return df[[low[c.lower()] for c in cols]].set_axis(cols, axis=1)


def main(vpu_dir: str, vpu: str, out_dir: str):
    d = pathlib.Path(vpu_dir)
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    vaa = dbf(d / "NHDPlusAttributes/PlusFlowlineVAA.dbf",
              ["ComID", "Hydroseq", "DnHydroseq", "LengthKM", "TotDASqKM", "StreamOrde", "Divergence", "Pathlength"])
    erom_path = next((d / "EROMExtension").glob("EROM_MA0001.DBF"))
    erom = dbf(erom_path, ["ComID", "Q0001E", "V0001E"])
    fl = gpd.read_file(d / "NHDSnapshot/Hydrography/NHDFlowline.shp", engine="pyogrio")
    fl = fl.rename(columns={c: c.upper() for c in fl.columns if c != "geometry"})  # some VPUs use lower case
    fl = fl[["COMID", "GNIS_NAME", "WBAREACOMI", "FTYPE", "geometry"]].rename(columns={"COMID": "ComID"})

    net = vaa.merge(erom, on="ComID", how="left").merge(fl.drop(columns="geometry"), on="ComID", how="left")
    hs = net.set_index("Hydroseq")["ComID"]
    net["dn_comid"] = net["DnHydroseq"].map(hs)  # null at network outlets / VPU exits
    net = net.rename(columns={
        "ComID": "comid", "Hydroseq": "hydroseq", "DnHydroseq": "dn_hydroseq", "LengthKM": "length_km",
        "TotDASqKM": "totda_sqkm", "StreamOrde": "stream_order", "Divergence": "divergence",
        "Pathlength": "pathlength_km", "Q0001E": "q_ma_cfs", "V0001E": "v_ma_fps",
        "GNIS_NAME": "gnis_name", "WBAREACOMI": "wb_comid", "FTYPE": "ftype"})
    for c in ["comid", "hydroseq", "dn_hydroseq", "dn_comid", "wb_comid"]:
        net[c] = net[c].astype("Int64")
    net["vpu"] = vpu
    net.to_parquet(out / f"{vpu}_network.parquet", index=False)

    geo = fl[fl["ComID"].isin(net["comid"].astype("int64"))].rename(columns={"ComID": "comid"})
    geo = geo[["comid", "geometry"]].to_crs(4269)
    geo["geometry"] = geo.geometry.force_2d()
    geo.to_parquet(out / f"{vpu}_flowlines.parquet", index=False)
    print(vpu, len(net), "flowlines;", int(net["dn_comid"].isna().sum()), "without a downstream line")


if __name__ == "__main__":
    main(*sys.argv[1:4])
