import pandas as pd, sys
v=sys.argv[1]
n=pd.read_parquet(f'data/{v}_network.parquet').set_index('comid')
up={}
for c,d in zip(n.index,n.dn_comid):
    up.setdefault(d,[]).append(c)
for c in map(int,sys.argv[2:]):
    print('== start',c)
    x=c
    for k in range(6):
        r=n.loc[x]
        print(f'  {x} {r.gnis_name} wb={r.wb_comid} {r.ftype} len={r.length_km} da={r.totda_sqkm} div={r.divergence} ups={[(u,n.loc[u].gnis_name,n.loc[u].totda_sqkm) for u in up.get(x,[])]}')
        x=r.dn_comid
        if pd.isna(x) or x not in n.index: break
